import os
import json
import random
from datetime import datetime, timezone, timedelta
from google import genai
from google.genai import types
from pydantic import BaseModel, Field


TOPICS = [
    ("개인의 소신", "타인의 시선이나 세상의 기준에 흔들리지 않고 자기만의 신념과 중심을 지키는 태도"),
    ("사랑", "소유나 감정의 요동을 넘어 상대를 존중하고 함께 성장하며 곁을 지키는 의지로서의 사랑"),
    ("고독과 자기 이해", "혼자 있는 시간을 두려워하지 않고 내면의 질문과 마주하며 자신을 깊이 이해하는 힘"),
    ("용기와 선택", "불확실함과 두려움 앞에서도 스스로의 선택을 믿고 한 걸음 내딛는 단단한 태도"),
    ("시간과 삶의 밀도", "흘러가는 시간을 미루지 않고 오늘 눈앞에 놓인 하루를 온전하게 살아내는 성찰"),
    ("예술과 시선", "익숙한 일상과 평범한 사물 속에서 고유한 아름다움과 의미를 발견하는 섬세한 감각"),
    ("절제와 평온", "외부의 소란과 불필요한 집착을 덜어내고 내면의 고요한 질서를 회복하는 지혜"),
]


class PassageItem(BaseModel):
    topic: str = Field(description="오늘의 지정 주제명")
    title: str = Field(description="발췌된 원문의 핵심 통찰을 담은 담백한 소제목 (22자 이내)")
    text: str = Field(
        description="저작권이 만료된(사후 70년 이상 경과) 실제 고전 문학·철학·서간문 원문에서, 문장을 임의로 요약하거나 축약하지 않고 앞뒤 맥락 없이도 의미가 온전히 완결되는 핵심 2~3문장(공백 포함 150~220자 내외)만 연속된 원문 그대로 발췌·번역한 문단."
    )
    author: str = Field(description="원작자와 작품명 (예: 라이너 마리아 릴케, 《젊은 시인에게 보내는 편지》)")


def main():
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    kst = timezone(timedelta(hours=9))
    now_kst = datetime.now(kst)
    today_key = now_kst.strftime("%Y-%m-%d")

    data_path = "data.json"
    if os.path.exists(data_path):
        with open(data_path, "r", encoding="utf-8") as f:
            all_data = json.load(f)
    else:
        all_data = {}

    sorted_values = [v for v in all_data.values() if isinstance(v, dict)]
    last_topic = sorted_values[-1].get("topic", "") if sorted_values else ""

    recent_entries = [
        f"{v.get('author', '')} - {v.get('title', '')}"
        for v in sorted_values[-45:]
    ]

    candidate_topics = [t for t in TOPICS if t[0] != last_topic] or TOPICS
    topic_name, topic_desc = random.choice(candidate_topics)

    client = genai.Client(api_key=api_key)

    prompt = f"""
기준 날짜: {today_key}
오늘의 지정 주제: [{topic_name}] ({topic_desc})

종이 노트에 부담 없이 손글씨로 필사하기 좋은 **2~3문장 분량(공백 포함 150~220자 내외)**의 고전 원문 발췌 카드 1편을 작성하라.

[엄격한 작성 기준]
1. 원전 제한 (AI 임의 창작 금지):
   - 반드시 실제로 존재하는 동서양 고전 문학, 철학, 에세이, 서간문(사후 70년 이상 경과하여 퍼블릭 도메인이 된 작품)의 실제 원문 구절을 바탕으로 발췌할 것.
   - AI가 임의로 지어낸 문장은 절대 쓰지 말 것.
   - 특정 국내 출판사의 한국어 번역본을 그대로 복제하지 말고, 원어 원문의 의미를 살려 담백하고 자연스러운 한국어로 직접 번역하여 작성할 것.
2. 요약 금지 및 핵심 원문 그대로 추출 (매우 중요):
   - 긴 문단을 임의로 줄이거나 재구성하여 '요약'하지 말 것.
   - 원작의 한 문단 속에서 앞뒤 설명 없이도 단독으로 의미가 온전히 전해지는 **핵심 2~3문장만 연속된 원문 그대로 추출**할 것.
   - 전체 분량은 반드시 **공백 포함 150~220자 내외**, 문장 수는 **2~3문장**으로 맞출 것.
3. 주제 적합성:
   - 반드시 오늘의 주제인 [{topic_name}]에 깊이 맞닿아 있는 구절을 고를 것.
   - 너무 차갑거나 교훈적인 훈계조보다는, 이성적이면서도 다정하고 인간적인 온기가 느껴지는 구절을 우선 선별할 것.
4. 중복 회피:
   - 아래 최근 45일간 이미 사용된 작품·구절과 겹치지 않는 새로운 저자 또는 새로운 구절을 선택할 것:
   {json.dumps(recent_entries, ensure_ascii=False)}
5. 형식:
   - 본문(text)에는 줄바꿈(\\n) 없이 한 문단으로 자연스럽게 이어지게 작성할 것.
"""

    models_to_try = ["gemini-3.5-flash-lite", "gemini-3-flash-preview", "gemini-3.5-flash"]
    response = None
    last_err = None

    for model_name in models_to_try:
        try:
            print(f"모델 시도 중: {model_name}")
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=PassageItem,
                    temperature=0.5,
                ),
            )
            break
        except Exception as e:
            print(f"[{model_name}] 실패: {e}")
            last_err = e

    if response is None:
        raise RuntimeError(f"모든 모델 호출 실패: {last_err}")

    parsed = json.loads(response.text)
    all_data[today_key] = parsed
    sorted_data = dict(sorted(all_data.items()))

    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(sorted_data, f, ensure_ascii=False, indent=2)

    print(f"[{today_key}] ({topic_name}) {parsed.get('author')} 업데이트 완료")


if __name__ == "__main__":
    main()
