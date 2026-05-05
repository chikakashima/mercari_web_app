from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import os
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")


@app.get("/", response_class=HTMLResponse)
async def show_form(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title_result": None,
            "description_result": None,
            "product_name": "",
            "condition": "",
            "features": "",
            "tone": "",
        },
    )


@app.post("/", response_class=HTMLResponse)
async def submit_form(
    request: Request,
    product_name: str = Form(...),
    condition: str = Form(...),
    features: str = Form(...),
    tone: str = Form("丁寧"),
):
    if tone == "":
        tone = "丁寧"

    prompt = f"""
以下の商品情報をもとに、メルカリ用の「商品タイトル3案」と「商品説明文」を作成してください。

【商品名】
{product_name}

【商品の状態】
{condition}

【特徴・付属品】
{features}

【文章の雰囲気】
{tone}

条件：
・タイトルは3案出す
・タイトルはそれぞれ方向性を変える
  1. 検索されやすさ重視
  2. シンプルで分かりやすい
  3. 魅力が伝わる訴求重視
・タイトルは40文字以内を目安にする
・商品説明文は丁寧で分かりやすくする
・購入したくなる魅力を伝える
・状態や付属品を明確にする
・過度な誇張はしない
・「ノークレーム」「ノーリターン」「返品不可」は絶対に使わない
・代わりに「状態は写真にてご確認ください」「気になる点があれば購入前にご質問ください」などを使う
・必ず titles と description を含むJSONだけで返す

JSON形式：
{{
  "titles": [
    "検索重視のタイトル",
    "シンプルなタイトル",
    "訴求重視のタイトル"
  ],
  "description": "商品説明文"
}}
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content": "あなたはメルカリ販売に詳しいセールスコピーライターです。必ずJSON形式だけで返答してください。",
            },
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
    )

    ai_text = response.choices[0].message.content

    try:
        data = json.loads(ai_text)
        titles = data.get("titles", [])
        title_result = "\n".join(titles)
        description_result = data.get("description", "")
    except json.JSONDecodeError:
        title_result = "タイトルの取得に失敗しました"
        description_result = ai_text

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title_result": title_result,
            "description_result": description_result,
            "product_name": product_name,
            "condition": condition,
            "features": features,
            "tone": tone,
        },
    )