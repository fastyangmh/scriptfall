"""Regenerate the class tables inside the authored Traditional Chinese player guide."""
import argparse
from collections import Counter
from pathlib import Path

from scriptfall.game.classes import CLASSES
from scriptfall.game.skills import SKILLS


ROOT = Path(__file__).resolve().parents[1]
GUIDE = Path('docs/gameplay/SKILL_CATALOG.zh-TW.md')
START = '<!-- generated skill catalog: start -->'
END = '<!-- generated skill catalog: end -->'
CLASS_LABELS = {
    'warrior': '戰士', 'ranger': '遊俠', 'mage': '法師', 'rogue': '盜賊',
    'martial_artist': '武術家', 'summoner': '召喚師', 'knight': '騎士',
    'barbarian': '野蠻人', 'assassin': '刺客',
}
TARGET = {'self': '自身', 'single': '單體', 'direction': '方向', 'position': '指定位置',
          'around_player': '周身'}


def tables():
    """Names, IDs, unlocks and base costs come from the same catalog used for play."""
    if set(CLASS_LABELS) != set(CLASSES):
        raise ValueError('Update Chinese class labels for the current roster')
    active = {s for cls in CLASSES.values() for s in cls.active_skills}
    passive = {s for cls in CLASSES.values() for s in cls.passives}
    if active & passive or active | passive != set(SKILLS):
        raise ValueError('Active and passive class catalogs must cover every skill exactly')
    owners = Counter(s for cls in CLASSES.values() for s in (*cls.active_skills, *cls.passives))
    shared = '、'.join(f'{SKILLS[s].name}（`{s}`，{owners[s]} 個職業）' for s in sorted(owners) if owners[s] > 1)
    lines = [
        f'全遊戲有 **{len(active | passive)} 種不同的職業技能**，其中 {len(active)} 種主動、{len(passive)} 種被動。'
        f'職業表會分別列出共用技能。共用項目為 {shared}，全遊戲總數只計一次。',
        '', '| 職業 | 主動 | 被動 | 初始免費精通 |', '| --- | ---: | ---: | ---: |',
    ]
    for key, label in CLASS_LABELS.items():
        cls = CLASSES[key]
        lines.append(f'| [{label} {cls.name}](#{cls.name.lower().replace(" ", "-")}) | '
                     f'{len(cls.active_skills)} | {len(cls.passives)} | {len(cls.skills)} |')
    for key in CLASS_LABELS:
        cls = CLASSES[key]
        lines.extend(['', f'## {cls.name}', '',
                      f'{CLASS_LABELS[key]}使用 {cls.resource_name} 作為職業資源。', '',
                      '| 遊戲技能名稱 | Python ID | 類型／瞄準 | 需求等級 | 來源 | 資源／冷卻 |',
                      '| --- | --- | --- | ---: | --- | --- |'])
        for skill_id in (*cls.active_skills, *cls.passives):
            skill = SKILLS[skill_id]
            if skill_id in cls.skills[:4]:
                source = '起始・已入盤'
            elif skill_id in cls.skills:
                source = '起始・收藏'
            else:
                source = '學習／掉落'
            if skill_id in cls.passives:
                kind, cost = '被動', '—'
            else:
                kind = '主動・' + TARGET[skill.targeting.value]
                cost = f'{skill.resource_cost:g}／{skill.cooldown:g} 秒'
            lines.append(f'| {skill.name} | `{skill_id}` | {kind} | {skill.unlock_level} | {source} | {cost} |')
    return '\n'.join(lines)


def updated_text(path):
    text = path.read_text(encoding='utf-8')
    if text.count(START) != 1 or text.count(END) != 1 or text.index(END) < text.index(START):
        raise ValueError('Expected one generated skill catalog block')
    before, _, rest = text.partition(START)
    _, _, after = rest.partition(END)
    return before + START + '\n\n' + tables() + '\n\n' + END + after


def check(root=ROOT):
    path = Path(root) / GUIDE
    try:
        if updated_text(path) == path.read_text(encoding='utf-8'):
            return []
    except (OSError, ValueError) as error:
        return [f'{GUIDE}: {error}']
    return [f'{GUIDE}: class catalog differs; run python -m tools.skill_catalog_docs --write']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='update only the generated class tables')
    args = parser.parse_args()
    if args.write:
        path = ROOT / GUIDE
        path.write_text(updated_text(path), encoding='utf-8')
    else:
        errors = check()
        if errors:
            raise SystemExit('\n'.join(errors))


if __name__ == '__main__':
    main()
