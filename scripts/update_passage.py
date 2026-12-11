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
    ("겸손과 태도", "자기 확신이나 오만에 빠지지 않고 스스로의 한계와 무지를 인정하며 세상과 배움을 낮고 단단한 마음으로 대하는 품격"),
    ("절제와 평온", "외부의 소란과 불필요한 집착을 덜어내고 내면의 고요한 질서를 회복하는 지혜"),
    ("걱정과 고민", "통제할 수 없는 미래의 불안을 미리 끌어당기지 않고 지금 내가 할 수 있는 일에 집중하는 단단한 이성"),
    ("무소유와 비움", "물질이나 타인의 인정에 얽매이지 않고 가볍고 자유로운 상태로 삶의 본질만을 남기는 태도"),
]


class PassageItem(BaseModel):
    topic: str = Field(description="오늘의 지정 주제명")
    title: str = Field(description="발췌된 원문의 핵심 통찰을 담은 담백한 소제목 (22자 이내)")
    text: str = Field(
        description=(
            "저작권이 만료된(사후 70년 이상 경과) 실제 고전 문학·철학·잠언집·서간문 원문에서 발췌하여 "
            "직역투와 비문을 완전히 교정한 담백하고 유려한 한국어 문어체('~다 / ~한다 / ~이다' 체) 산문(공백 포함 320~430자 내외, 3~5문장). "
            "조사(이/가, 을/를)와 서술어(능동/피동) 호응이 완벽하게 맞는 출판 교열 수준의 문장으로 작성."
        )
    )
    author: str = Field(description="원작자와 작품명 (예: 마르쿠스 아우렐리우스, 《명상록》)")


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

종이 노트에 천천히 손글씨로 필사하기 좋은 3~5문장 분량(공백 포함 320~430자 내외)의 고전 원문 발췌 카드 1편을 작성하라.

[엄격한 작성 기준]
1. 원전 제한 (AI 임의 창작 금지):
   - 반드시 실제로 존재하는 동서양 고전 문학, 철학, 에세이, 서간문, 그리고 《명상록》·《도덕경》·《잠언집》·《차라투스트라는 이렇게 말했다》 같은 고전 아포리즘·잠언서(사후 70년 이상 경과하여 퍼블릭 도메인이 된 작품)의 실제 원문 구절을 바탕으로 발췌할 것.
   - AI가 임의로 지어낸 문장은 절대 쓰지 말 것.
   - 특정 국내 출판사의 기존 한국어 번역본을 그대로 복제하지 말고, 원문의 의미를 살려 직접 한국어로 번역할 것.
2. 한국어 어미 통일 및 맞춤법 · 교열 규칙 (최우선 준수):
   - [어미 통일 - 담백한 문어체] 원문의 시점(편지·독백·잠언 등)과 관계없이 모든 문장의 종결 어미를 반드시 '~다 / ~한다 / ~이다' 체(해라체 문어체)로 통일할 것. ('~합니다', '~습니다', '~십시오', '~요' 절대 금지)
   - [조사·서술어 호응] '마음을 흔들리지 말아야 한다'(목적격 조사 '을/를' + 피동사 '흔들리다' 충돌) 같은 비문을 절대 쓰지 말 것. 피동사 앞에는 반드시 주격 조사('이/가')를 쓰고('마음이 흔들리지 말아야 한다'), 능동·피동 호응을 정확히 맞출 것.
   - [직역투·이중 피동 금지] '~되어진다', '~에 있어서', '~로부터의', '~보다 더 ~를 ~하면서 찾을 수 없다' 같은 영어식 직역 어순과 불필요한 피동 표현을 완전히 배제할 것.
   - [최종 교열 검수] 출력 전 완성된 문단 전체를 한국어 편집자 시선으로 검수하여 맞춤법, 띄어쓰기, 조사, 문장 호흡이 완벽히 매끄러운 상태인지 확인한 뒤 반환할 것.
3. 주제 적합성 및 중복 회피:
   - 반드시 오늘의 주제인 [{topic_name}]에 깊이 맞닿아 있는 구절을 고를 것.
   - 감상적 미사여구는 피하고 자기만의 시선과 주체적 통찰이 담긴 단단한 구절을 우선 선별할 것.
   - 잠언집·아포리즘 책에서 발췌할 경우, 주제가 자연스럽게 이어지는 3~4개의 연결된 잠언 문단으로 구성할 것.
   - 아래 최근 45일간 이미 사용된 작품·구절과 겹치지 않는 새로운 저자 또는 새로운 구절을 선택할 것:
   {json.dumps(recent_entries, ensure_ascii=False)}
4. 형식:
   - 본문(text)에는 줄바꿈(\\n) 없이 한 문단으로 자연스럽게 이어지게 작성할 것.
"""

    models_to_try = ["gemini-3-flash-preview", "gemini-3.5-flash", "gemini-3.5-flash-lite"]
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
                    temperature=0.35,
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
