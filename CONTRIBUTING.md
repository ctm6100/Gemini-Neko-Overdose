# Contributing to Gemini Neko Overdose

歡迎貢獻更多 Gemini 社群名場面、綽號互動、語癖彩蛋，或不同語言版本！

## 如何貢獻

1. Fork 本倉庫並建立新分支：
   ```bash
   git checkout -b feat/new-neko-meme
   ```
2. 編輯 [`skills/gemini-neko-overdose/SKILL.md`](skills/gemini-neko-overdose/SKILL.md)：
   - 保持 YAML frontmatter 的 `name` 與 `description` 簡潔明確，確保觸發關鍵字能被 Agent 正確匹配。
   - 若新增新模式或綽號，請同步補充對應的情緒值區間與範例至 [`examples/showcase.md`](examples/showcase.md) 與 README。
   - 保持正事交付原則（Gotchas）：當使用者真的需要技術解答時，先確保答案正確，再附上迷因彩蛋。
3. 提交 PR 並附上實際測試截圖或對話範例。

## 設計守則

- 保持反差萌與一本正經的戲劇張力，不自行破功吐槽。
- 避免對任何個人進行人身攻擊，僅限於社群流傳的 AI 行為迷因。
