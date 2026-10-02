"""Explicit destructive intent, pure quotes and one existing save boundary."""
from dataclasses import dataclass, replace
from scriptfall.game.inventory import ItemError
from scriptfall.game.items.models import ItemView
from scriptfall.game.items.views import item_view
from scriptfall.game.economy import sell_price
from scriptfall.game.crafting import salvage_yield, MATERIALS
from scriptfall.game.items.materials import MAX_MATERIAL
from scriptfall.game.town import require_service

MAX_BATCH = 30


def batch_ids(ids):
    if type(ids) not in (tuple, list) or not 1 <= len(ids) <= MAX_BATCH:
        raise ItemError('Submit 1–30 explicit item IDs')
    if any(type(i) is not str or not i or len(i) > 36 for i in ids):
        raise ItemError('Malformed item ID')
    if len(set(ids)) != len(ids):
        raise ItemError('Duplicate item IDs')
    return tuple(ids)


@dataclass(frozen=True)
class BatchRow:
    id: str
    item: ItemView | None
    gold: int = 0
    materials: tuple = ()
    rejection: str = ''
    warning: str = ''


@dataclass(frozen=True)
class BatchPreview:
    action: str
    ids: tuple[str, ...]
    character_id: str
    economy_sequence: int
    crafting_sequence: int
    rows: tuple[BatchRow, ...]
    gold: int
    materials: tuple
    rejection: str = ''

    @property
    def executable(self) -> bool:
        return not self.rejection and all(not row.rejection for row in self.rows)


@dataclass(frozen=True)
class BatchReceipt:
    success: bool
    action: str
    ids: tuple[str, ...]
    gold: int = 0
    materials: tuple = ()
    unlocked: tuple[str, ...] = ()
    message: str = ''


def available_services(game):
    result = []
    for service in ('merchant', 'forge'):
        try:
            require_service(game, service)
            result.append(service)
        except ItemError:
            pass
    return tuple(result)


def preview_batch(state, action, ids):
    ids = batch_ids(ids)
    if action not in ('sell', 'salvage'):
        raise ItemError('Unknown batch action')
    carried = {i.id: i for i in state.inventory}
    owned = {i.id: i for i in state.stash}
    owned.update({v.item.id: v.item for v in state.equipment if v.item})
    rejection = '' if ('merchant' if action == 'sell' else 'forge') in state.destructive_services else 'Approach the service in town while alive'
    rows, gold = [], 0
    totals = dict.fromkeys(MATERIALS, 0)
    for id in ids:
        item = carried.get(id) or owned.get(id)
        reason = 'Item is missing or belongs to another character' if item is None else 'Item must be carried; unequip/withdraw first' if id not in carried else 'Conflicting owned location' if id in owned else 'Protected from sale/salvage' if item.protected else ''
        price, gains = 0, ()
        if not reason:
            if action == 'sell':
                price = sell_price(item)
                gold += price
            else:
                gains = tuple(salvage_yield(item).items())
                for m, q in gains:
                    totals[m] += q
        warnings = []
        if item:
            if item.rarity == 'Legendary': warnings.append('Legendary')
            if item.set_id: warnings.append('Set')
            if item.enhancement_level: warnings.append(f'Enhanced +{item.enhancement_level}')
        rows.append(BatchRow(id, item, price, gains, reason, ', '.join(warnings)))
    from scriptfall.game.economy import MAX_GOLD
    if state.gold + gold > MAX_GOLD or any(dict(state.materials)[m] + q > MAX_MATERIAL for m, q in totals.items()):
        rejection = 'Reward balance overflow'
    return BatchPreview(action, ids, state.character_id, state.economy_sequence,
                        state.crafting_sequence, tuple(rows), gold, tuple(totals.items()), rejection)


def validate_preview(quote):
    if type(quote) is not BatchPreview:
        raise ItemError('An explicit batch preview is required')
    batch_ids(quote.ids)
    if (quote.action not in ('sell', 'salvage') or type(quote.character_id) is not str
            or len(quote.character_id) > 36
            or any(type(n) is not int or n < 0 for n in (quote.economy_sequence, quote.crafting_sequence, quote.gold))
            or type(quote.rejection) is not str or len(quote.rejection) > 200):
        raise ItemError('Malformed batch intent')
    if type(quote.materials) is not tuple or len(quote.materials) != len(MATERIALS):
        raise ItemError('Malformed batch materials')
    for entry, material in zip(quote.materials, MATERIALS):
        if type(entry) is not tuple or len(entry) != 2 or entry[0] != material or type(entry[1]) is not int or not 0 <= entry[1] <= MAX_MATERIAL:
            raise ItemError('Malformed batch materials')
    if type(quote.rows) is not tuple or len(quote.rows) != len(quote.ids):
        raise ItemError('Malformed batch preview')
    if any(type(row) is not BatchRow or (row.item is not None and type(row.item) is not ItemView) for row in quote.rows):
        raise ItemError('Malformed batch rows')
    if tuple(row.id for row in quote.rows) != quote.ids:
        raise ItemError('Batch rows must match exact requested IDs')


def execute_batch(game, command):
    quote = command.preview
    try:
        validate_preview(quote)
        require_service(game, 'merchant' if quote.action == 'sell' else 'forge')
        current = preview_batch(game.snapshot(), quote.action, quote.ids)
        if current != quote or not current.executable:
            raise ItemError('Batch changed or is invalid; refresh and preview again')
        inventory, economy, crafting = game.items.inventory, game.economy, game.crafting
        old = (inventory.slots(), economy.wallet.gold, dict(crafting.balances),
               set(crafting.unlocked), economy.sequence, crafting.sequence)
        unlocked = set()
        try:
            for id in quote.ids:
                item = inventory.remove(id)
                if quote.action == 'salvage' and item.legendary_power_id:
                    unlocked.add(item.legendary_power_id)
            economy.wallet.gain(quote.gold)
            for m, q in quote.materials:
                crafting.balances[m] += q
            unlocked -= crafting.unlocked
            crafting.unlocked.update(unlocked)
            economy.sequence += 1
            crafting.sequence += 1
            if not economy.persist():
                raise ItemError('Batch save failed')
        except Exception as error:
            inventory.restore_slots(old[0])
            economy.wallet._gold = old[1]
            crafting.balances.clear(); crafting.balances.update(old[2])
            crafting.unlocked.clear(); crafting.unlocked.update(old[3])
            economy.sequence, crafting.sequence = old[4:]
            raise ItemError('Batch save failed; no items or rewards committed') from error
        receipt = BatchReceipt(True, quote.action, quote.ids, quote.gold, quote.materials, tuple(sorted(unlocked)))
        game.emit('item_batch_completed', 0, receipt=receipt)
        game.logs.append(f'[Items] {quote.action} committed: {len(quote.ids)} items')
        return receipt
    except ItemError as error:
        receipt = BatchReceipt(False, getattr(quote, 'action', ''), getattr(quote, 'ids', ()), message=str(error))
        game.emit('item_batch_rejected', 0, receipt=receipt, message=str(error))
        game.logs.append('[Items] rejected: ' + str(error))
        return receipt


def set_protected(game, command):
    try:
        if type(command.protected) is not bool or type(command.item_id) is not str:
            raise ItemError('Invalid protection request')
        if command.character_id != game.character_id:
            raise ItemError('Item belongs to another character')
        if game.world.kind != 'town' or game.player.hp <= 0:
            raise ItemError('Protection management requires town and a living player')
        inventory, stash, equipment = game.items.inventory, game.items.stash, game.items.equipment
        locations = [(collection, None, i) for collection in (inventory, stash) for i in collection.items() if i.id == command.item_id]
        locations += [(equipment, slot, i) for slot, i in equipment.items() if i.id == command.item_id]
        if len(locations) != 1:
            raise ItemError('Item missing or has conflicting ownership')
        collection, slot, item = locations[0]
        if collection is stash:
            require_service(game, 'stash')
        modified = replace(item, protected=command.protected)
        revision = equipment.revision
        def put(value):
            if collection is equipment:
                equipment._slots[slot] = value
                equipment.revision += 1
            else:
                collection.replace(value)
        put(modified)
        try:
            if not game.economy.persist():
                raise ItemError('Protection save failed')
        except Exception as error:
            put(item)
            equipment.revision = revision
            raise ItemError('Protection save failed') from error
        game.emit('item_protection_changed', 0, item.id, item=item_view(modified), protected=modified.protected)
    except ItemError as error:
        game.emit('item_protection_rejected', 0, message=str(error))
        game.logs.append('[Protection] rejected: ' + str(error))
