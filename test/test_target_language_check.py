"""The page-level language check, which re-translates a whole page when it fails."""

from types import SimpleNamespace

import pytest

from manga_translator import MangaTranslator

CHINESE = ['你在說什麼啊', '這裡是我的房間', '快點出去', '等一下，聽我說', '真的很對不起', '我不是故意的',
           '那你打算怎麼辦', '明天再來吧', '今天已經很晚了', '好吧，我知道了', '謝謝你的幫忙']
JAPANESE = ['何を言っているの', 'ここは私の部屋です', '早く出て行って', 'ちょっと待って', '本当にごめんなさい', 'わざとじゃない',
            'どうするつもりなの', 'また明日来てね', '今日はもう遅いです', 'わかりました', 'ありがとう']


@pytest.mark.asyncio
@pytest.mark.parametrize('lines, target, passes', [
    (CHINESE, 'CHT', True),
    (CHINESE, 'CHS', True),
    (JAPANESE, 'CHT', False),
    (CHINESE, 'JPN', False),
])
async def test_both_chinese_scripts_count_as_chinese(lines, target, passes):
    regions = [SimpleNamespace(translation=line) for line in lines]
    check = MangaTranslator._check_target_language_ratio
    assert await check(None, regions, target) is passes
