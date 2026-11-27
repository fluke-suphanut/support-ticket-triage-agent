# Support Ticket Triage Agent

![Support Ticket Triage Agent banner](docs/banner.png)

Portfolio: https://suphanut.pages.dev

โปรเจกต์นี้เป็น **AI Support Ticket Triage Agent** ในรูปแบบ API  
มีหน้าที่คัดกรอง (triage) ticket จากลูกค้า วิเคราะห์ความเร่งด่วน เรียกใช้เครื่องมือภายใน และตัดสินใจขั้นตอนถัดไป เช่น การตอบอัตโนมัติ การส่งต่อผู้เชี่ยวชาญ หรือการ escalate ให้มนุษย์ดูแล

ระบบรองรับการทำงาน **ทั้งแบบใช้ LLM และแบบ rule-based fallback**  
สามารถรันและทดสอบได้แม้ **ไม่ใส่ OpenAI API key**

---

## ความสามารถหลัก

- จำแนกระดับความเร่งด่วน: `critical / high / medium / low`
- ดึงข้อมูลสำคัญ: product, issue type, sentiment
- เรียกใช้ tools อย่างน้อย 2 ตัว:
  - `customer_history`
  - `kb_search`
- ตัดสินใจ `next_action`:
  - `auto_respond`
  - `route_to_specialist`
  - `escalate_to_human`
- รองรับการสนทนาแบบหลาย turn ด้วย `conversation_id`
- ตอบกลับภาษาไทยเป็นหลัก

---

## โครงสร้างโปรเจกต์

```text
support-ticket-triage-agent/
├─ app/
│  ├─ api/v1/              # API routes
│  ├─ agent/               # prompt, rules, decision, orchestrator
│  ├─ tools/               # tool registry + implementations
│  ├─ schemas/             # Pydantic schemas
│  ├─ services/            # data loader, memory store, LLM wrapper
│  └─ core/                # config, logging
├─ data/                   # customers, KB, routing, tickets
├─ tests/                  # pytest tests
├─ docs/                   # system_prompt.md, writeup.md
├─ requirements.txt
└─ README.md
```

## วิธีติดตั้งและรัน

### 1. เตรียม Environment

ต้องใช้ Python 3.10+

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
```

### 2. ติดตั้ง Dependencies

```bash
pip install -r requirements.txt
```

### 3. ตั้งค่า Environment Variables

`.env`

```bash
# Environment
APP_ENV=dev

# OpenAI
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4o-mini

# Data
DATA_DIR=data

# API
HOST=0.0.0.0
PORT=8000

# Logging
LOG_LEVEL=INFO
```

### การรัน API

```bash
uvicorn app.main:app --reload --port 8000
```

### Healthcheck

```bash
GET http://localhost:8000/health
```

### การใช้งาน Chat API

Endpoint

```bash
POST /v1/chat
```

### ตัวอย่าง Request

```json
{
  "conversation_id": "conv_demo_001",
  "customer_id": "cust_001",
  "message": "ผมอัปเกรดเป็น Pro ไม่ได้ และเห็น pending charge หลายรายการ ช่วยตรวจสอบให้หน่อยครับ"
}
```

### ตัวอย่าง Response

```json
{
"triage": {
"urgency": "critical",
"issue_type": "billing_duplicate_charges",
"sentiment": "angry"
},
"tools_used": [...],
"next_action": "escalate_to_human",
"reply": "ขออภัยในความไม่สะดวก..."
}
```

### การรัน Tests

รันจาก root directory ของโปรเจกต์

```bash
pytest -q
```

### หาก test ผ่านทั้งหมด จะเห็น:

```bash
8 passed in X.XXs
```

### Mock Data

ข้อมูลจำลองทั้งหมดอยู่ในโฟลเดอร์ `data/`

- `customers/customer_profiles.json`

- `kb/faq.json`

- `kb/docs.json`

- `routing/specialist_map.json`

- `tickets/sample_tickets.json`

ใช้แทนระบบจริง เช่น CRM, Knowledge Base และ Incident System

### เอกสารประกอบ

[system_prompt.md](docs/system_prompt.md) – system prompt ที่ควบคุมพฤติกรรม agent

[writeup.md](docs/writeup.md) – technical write-up สรุปการออกแบบ
