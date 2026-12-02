# claude-project1
## ChatGPT（OpenAI API）連携ツール

`tools/chatgpt_assistant.py` で、授業案や教材を ChatGPT に送ってレビュー・相談ができます。

### 準備

```bash
pip install -r requirements.txt
export OPENAI_API_KEY="sk-..."   # https://platform.openai.com/api-keys で発行
export OPENAI_MODEL="gpt-4o-mini" # 任意（モデルを変えたいとき）
```

### 使い方

```bash
# 1回だけ質問
python tools/chatgpt_assistant.py ask "Does he ~? を導入するウォームアップを3つ"

# 指導案・教材（.md / .txt / .docx）をレビュー
python tools/chatgpt_assistant.py review hawaii_input_task_lesson_plan.md
python tools/chatgpt_assistant.py review materials/hawaii_input_task_student_handout.docx --focus "難易度"

# 資料を前提に対話
python tools/chatgpt_assistant.py chat --file hawaii_input_task_lesson_plan.md

# 使えるモデルの一覧
python tools/chatgpt_assistant.py models
```

API キーはリポジトリにコミットしないでください（`.env` は `.gitignore` 済み）。
