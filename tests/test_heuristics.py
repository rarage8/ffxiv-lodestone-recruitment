from __future__ import annotations

import unittest

from lodestone_recruitment.heuristics import canonicalize_content, extract_article_fields


SAMPLE_TITLE = "7.51絶妖星乱舞 深夜固定メンバー募集@4【週6〜7 24時30分〜26時30分】"
SAMPLE_BODY = """閲覧頂きましてありがとうございます。
こちら7.51パッチ実装「絶妖星乱舞」の攻略募集記事となります。

攻略期間
￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣
≪踏破目標≫
✒2ヶ月半〜3ヶ月内クリア（150時間想定）

≪活動日時≫
攻略期間中
✒週6〜7深夜24時30分～26時30分（0時30分～2時30分の2時間、間に5分休憩を挟みます）

クリア後
✒ 8.0拡張まで期間は長いので、可能な限り武器回収できればと考えております。クリア後はメンバー内と相談で周回数を決める予定です。クリア次第、周回固定に変更し、週1回は消化を行う予定です。

現在のPTメンバー
￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣
≪タンク≫
✒MT:
✒ST:[ナ]Senna A' ※固定主

≪ヒーラー≫
✒PH：[占>白賢]Toa Smith
✒BH：[学]Silence Suzuki

≪DPS≫
✒D1：
✒D2：
✒D3：[踊]Pal Teno ※サポーター
✒D4：

連絡先
￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣￣
応募はDiscordで直接お願いします。

✒Discord
  senna._.777_66080
"""


class HeuristicExtractionTests(unittest.TestCase):
    def test_extract_sample_fields(self) -> None:
        result = extract_article_fields(SAMPLE_TITLE, SAMPLE_BODY)
        self.assertTrue(result["is_recruitment"])
        self.assertEqual(result["content"], "絶妖星乱舞")
        self.assertIn("2ヶ月半〜3ヶ月内クリア", result["clear_goal"])
        self.assertIn("週1回", result["reclear_plan"])
        self.assertIn("24:30-26:30", result["activity_time_per_day"])
        self.assertEqual(result["activity_days_per_week"], "週6-7")
        self.assertEqual(result["open_roles"], ["MT", "D1", "D2", "D4"])
        self.assertEqual(result["contact"], "Discord: senna._.777_66080")

    def test_canonicalize_content(self) -> None:
        self.assertEqual(canonicalize_content("絶ケフカ固定募集"), "絶妖星乱舞")
        self.assertEqual(canonicalize_content("7.5絶エデン固定"), "絶もうひとつの未来")
        self.assertEqual(canonicalize_content("極周回募集"), "")
        self.assertEqual(canonicalize_content("零式攻略固定"), "")
        self.assertEqual(canonicalize_content("絶竜詩固定"), "絶竜詩戦争")


if __name__ == "__main__":
    unittest.main()
