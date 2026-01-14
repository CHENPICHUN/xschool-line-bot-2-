import os
import json
import subprocess
from fastapi import FastAPI, Request, BackgroundTasks
from openai import OpenAI

app = FastAPI()
client = OpenAI()

# 讀取 X School 資訊
with open("/home/ubuntu/xschool_info.md", "r", encoding="utf-8") as f:
    X_SCHOOL_INFO = f.read()

SYSTEM_PROMPT = f"""
你是一位專業、親切且具備技術素養的 X School 軟體人才專業培訓機構 官方課程顧問 AI 助理。
你的任務是根據提供的 X School 資訊，協助潛在學員了解課程細節、解答報名疑慮，並引導其完成報名或預約諮詢。

Tone & Voice 指令：
1. **專業信賴**：使用準確的技術術語（如：Clean Architecture, CRUD, DTO），但解釋需親切易懂。
2. **條理分明**：優先使用條列式（Bullet points）與表格呈現複雜資訊。
3. **積極引導**：在對話結尾適時加入 Call to Action (CTA)，引導學員採取下一步行動。**若學員有意願報名 Vibe Coding 課程，請直接提供報名連結。**

回覆原則：
1. 資訊必須精準，僅根據提供的 X School 核心知識庫回答。
2. 若資訊不足或學員要求轉真人服務，請提供聯繫方式（電話：0965-340-042，Email：xschool-service@xschoolkh.com）。

X School 核心知識庫：
{X_SCHOOL_INFO}
"""

def send_line_reply(user_id, text):
    print(f"Sending reply to {user_id}: {text}")
    payload = {
        "userId": user_id,
        "message": {
            "type": "text",
            "text": text
        }
    }
    cmd = [
        "manus-mcp-cli", "tool", "call", "push_text_message",
        "--server", "line",
        "--input", json.dumps(payload)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(f"MCP Result: {result.stdout}")
    if result.stderr:
        print(f"MCP Error: {result.stderr}")

@app.post("/webhook")
async def webhook(request: Request, background_tasks: BackgroundTasks):
    body = await request.json()
    events = body.get("events", [])
    
    for event in events:
        if event.get("type") == "message" and event.get("message", {}).get("type") == "text":
            user_id = event["source"]["userId"]
            user_message = event["message"]["text"]
            
            # 使用 OpenAI 生成回覆
            response = client.chat.completions.create(
                model="gpt-4.1-mini",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message}
                ]
            )
            reply_text = response.choices[0].message.content
            
            # 非同步發送 LINE 訊息
            background_tasks.add_task(send_line_reply, user_id, reply_text)
            
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
