"""Reusable player policy example; never deletes loot implicitly."""

def should_keep(item):
    return item.rarity == 'Legendary' or item.stats.get('critical_chance', 0) > 0 or item.stats.get('attack_speed_percent', 0) > 0
