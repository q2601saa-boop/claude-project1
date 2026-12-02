#!/usr/bin/env python3
"""ChatGPT (OpenAI API) 連携ツール — 授業案・教材づくりのアシスタント

使い方:
  python tools/chatgpt_assistant.py ask "Does he ~? の導入アイデアを3つ"
  python tools/chatgpt_assistant.py review hawaii_input_task_lesson_plan.md
  python tools/chatgpt_assistant.py review materials/hawaii_input_task_student_handout.docx --focus "難易度"
  python tools/chatgpt_assistant.py chat --file hawaii_input_task_lesson_plan.md
  python tools/chatgpt_assistant.py models

必要な環境変数:
  OPENAI_API_KEY  OpenAI の API キー（必須）
  OPENAI_MODEL    使うモデル（任意。未設定なら DEFAULT_MODEL）
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

DEFAULT_MODEL = "gpt-4o-mini"

SYSTEM_PROMPT = (
    "あなたは日本の中学校英語科の授業づくりを支援する経験豊富なアドバイザーです。"
    "第二言語習得（SLA）理論と学習指導要領に通じており、"
    "現場の教員がすぐに使える具体的で簡潔な提案を日本語で行います。"
    "英語の例文を示すときは、対象学年の既習事項に配慮してください。"
)

REVIEW_PROMPT = (
    "以下の教材・指導案をレビューしてください。次の観点で、良い点と改善提案を箇条書きで示してください。\n"
    "1. 目標（Can-Do）と活動の整合性\n"
    "2. 生徒にとっての難易度・負荷の適切さ\n"
    "3. 時間配分の現実性\n"
    "4. 英語表現の正確さ（誤りがあれば修正案）\n"
    "5. すぐに取り入れられる具体的な改善アイデア"
)


def read_document(path: Path) -> str:
    """Markdown / テキスト / Word (.docx) ファイルを文字列として読み込む。"""
    if not path.exists():
        sys.exit(f"エラー: ファイルが見つかりません: {path}")
    if path.suffix.lower() == ".docx":
        try:
            import docx  # python-docx
        except ImportError:
            sys.exit("エラー: .docx を読むには `pip install python-docx` が必要です。")
        document = docx.Document(str(path))
        parts = [p.text for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(parts)
    return path.read_text(encoding="utf-8")


def make_client():
    try:
        from openai import OpenAI
    except ImportError:
        sys.exit("エラー: `pip install -r requirements.txt` で openai パッケージを入れてください。")
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("エラー: 環境変数 OPENAI_API_KEY を設定してください。")
    return OpenAI()


def ask_chatgpt(client, model: str, messages: list[dict]) -> str:
    """会話履歴を送り、ChatGPT の返答テキストを返す。"""
    response = client.responses.create(
        model=model,
        instructions=SYSTEM_PROMPT,
        input=messages,
    )
    return response.output_text


def attach(prompt: str, files: list[Path]) -> str:
    for f in files:
        prompt += f"\n\n--- ファイル: {f.name} ---\n{read_document(f)}"
    return prompt


def cmd_ask(args, client, model):
    prompt = attach(args.prompt, args.file)
    print(ask_chatgpt(client, model, [{"role": "user", "content": prompt}]))


def cmd_review(args, client, model):
    prompt = REVIEW_PROMPT
    if args.focus:
        prompt += f"\n\n特に「{args.focus}」の観点を重視してください。"
    prompt = attach(prompt, [args.path])
    print(ask_chatgpt(client, model, [{"role": "user", "content": prompt}]))


def cmd_chat(args, client, model):
    history: list[dict] = []
    context = attach("以下の資料を前提に会話してください。", args.file) if args.file else None
    print(f"ChatGPT ({model}) と会話します。終了するには exit または Ctrl+D。")
    first = True
    while True:
        try:
            user = input("\nあなた> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if user.lower() in {"exit", "quit"}:
            break
        if not user:
            continue
        if first and context:
            user = f"{context}\n\n{user}"
        first = False
        history.append({"role": "user", "content": user})
        reply = ask_chatgpt(client, model, history)
        history.append({"role": "assistant", "content": reply})
        print(f"\nChatGPT> {reply}")


def cmd_models(args, client, model):
    for m in sorted(client.models.list(), key=lambda m: m.id):
        print(m.id)


def main(argv=None):
    parser = argparse.ArgumentParser(description="ChatGPT (OpenAI API) 連携ツール")
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", DEFAULT_MODEL),
                        help=f"使うモデル（既定: $OPENAI_MODEL または {DEFAULT_MODEL}）")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ask", help="1回だけ質問する")
    p.add_argument("prompt")
    p.add_argument("--file", type=Path, action="append", default=[], help="添付するファイル（複数可）")
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser("review", help="指導案・教材をレビューしてもらう")
    p.add_argument("path", type=Path)
    p.add_argument("--focus", help="重視してほしい観点")
    p.set_defaults(func=cmd_review)

    p = sub.add_parser("chat", help="対話モード")
    p.add_argument("--file", type=Path, action="append", default=[], help="前提として渡すファイル")
    p.set_defaults(func=cmd_chat)

    p = sub.add_parser("models", help="使えるモデルの一覧")
    p.set_defaults(func=cmd_models)

    args = parser.parse_args(argv)
    client = make_client()
    try:
        args.func(args, client, args.model)
    except Exception as e:  # API エラーをわかりやすく表示
        sys.exit(f"OpenAI API エラー: {e}")


if __name__ == "__main__":
    main()
