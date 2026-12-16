import os
import json
import random
from datetime import datetime, timezone, timedelta
from google import genai
from google.genai import types
from pydantic import BaseModel, Field


TOPICS = [
    ("문학 속 장면과 감각", "교훈이나 훈계 없이, 계절의 변화·풍경·사물과 인물의 미세한 감정을 섬세하게 포착한 소설·수필 속 한 장면"),
    ("사랑과 다정함", "거창한 당위나 의지보다 누군가를 아끼고 그리워하며 마음을 내어주는 인간적인 온기와 다정한 시선"),
    ("인간의 모순과 위트", "사람은 원래 서툴고 모순적이라는 사실을 너그럽고 위트 있게 꿰뚫어 보는 에세이·잠언 속 통찰"),
    ("흔들림과 다시 시작", "무조건 강해져야 한다는 압박 대신, 길을 잃고 넘어져도 괜찮다는 조용한 위로와 다시 일어서는 마음"),
    ("고독과 사색", "혼자 있는 고요한 시간 속에서 서두르지 않고 자기만의 질문과 내면을 들여다보는 사유"),
    ("개인의 소신", "타인의 시선이나 세상의 유행에 휩쓸리지 않고 자기만의 기준과 중심을 지키는 단단한 태도"),
    ("시간과 삶의 밀도", "흘러가는 시간을 조급해하지 않고 오늘 눈앞에 놓인 하루의 결을 온전하게 살아내는 성찰"),
    ("겸손과 태도", "스스로의 한계와 무지를 솔직히 인정하고 세상과 배움을 낮고 열린 마음으로 대하는 품격"),
]


class PassageItem(BaseModel):
    topic: str = Field(description="오늘의 지정 주제명")
    title: str = Field(description="발췌된 원문의 분위기를 담은 담백한 소제목 (22자 이내)")
    text: str = Field(
        description=(
            "저작권이 만료된(사후 70년 이상 경과) 실제 고전 소설·수필·서간문·철학·잠언집 원문에서 발췌하여 "
            "직역투와 오타·비문을 완전히 교정한 담백하고 유려한 한국어 문어체('~다 / ~한다 / ~이다' 체) 산문(공백 포함 320~430자 내외, 3~5문장). "
            "조사(이/가, 을/를)와 서술어(능동/피동) 호응이 완벽하고 사전에 없는 어색한 합성어가 없는 출판 교열 수준의 문장으로 작성."
        )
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

종이 노트에 천천히 손글씨로 필사하기 좋은 3~5문장 분량(공백 포함 320~430자 내외)의 고전 원문 발췌 카드 1편을 작성하라.

[엄격한 작성 기준]
1. 원전 제한 (AI 임의 창작 금지):
   - 반드시 실제로 존재하는 동서양 고전 소설, 수필, 서간문, 희곡, 철학, 아포리즘·잠언서(사후 70년 이상 경과하여 퍼블릭 도메인이 된 작품)의 실제 원문 구절을 바탕으로 발췌할 것.
   - AI가 임의로 지어낸 문장은 절대 쓰지 말 것.
   - 특정 국내 출판사의 기존 한국어 번역본을 그대로 복제하지 말고, 원문의 결을 살려 직접 한국어로 번역할 것.
2. 문체 다양성 및 훈계조 탈피 (매우 중요):
   - 매일 똑같은 자기계발서나 스토아 철학 훈계조('타인의 시선에 흔들리지 말아야 한다', '~할 때 비로소 단단한 중심이 선다' 등)로 결론 내리는 패턴을 피할 것.
   - 오늘의 주제인 [{topic_name}]이 문학·서간·위트·위로 계열일 경우, 가르치려 들지 않고 원작자 특유의 섬세한 묘사, 인간적인 따뜻함, 혹은 촌철살인의 유머가 살아 있는 구절을 고를 것.
3. 한국어 어미 통일 및 맞춤법 · 번역 교열 규칙 (최우선 준수):
   - [어미 통일 - 담백한 문어체] 모든 문장의 종결 어미를 반드시 '~다 / ~한다 / ~이다 / ~었다' 체(해라체 문어체)로 통일할 것. ('~합니다', '~습니다', '~십시오', '~요' 절대 금지)
   - [대명사 직역·합성 오타 금지] 원문의 'his/her/their own', 'itself' 같은 표현을 '그다움다운', '그다음다운', '그것다운'처럼 기계적으로 직역하거나 '-다움+다운' 형태로 중복 합성하지 말 것. 반드시 문맥에 맞는 자연스러운 한국어('가장 자기다운', '그 사람다운', '본연의', '스스로의')로 옮길 것.
   - [조사·서술어 호응] '마음을 흔들리지 말아야 한다' 같은 목적격·피동 충돌 비문을 절대 쓰지 말고, 주격 조사('이/가')와 서술어 호응을 정확히 맞출 것.
   - [직역투·이중 피동 금지] '~되어진다', '~에 있어서', '~로부터의' 같은 영어식 직역 어순을 완전히 배제할 것.
   - [최종 교열 검수] 출력 전 완성된 문단 전체를 한국어 편집자 시선으로 검수하여 사전에 없는 오타, 비문, 어색한 조사가 단 하나도 없는지 확인한 뒤 반환할 것.
4. 중복 회피 및 형식:
   - 아래 최근 45일간 이미 사용된 작품·구절과 겹치지 않는 새로운 저자 또는 새로운 구절을 선택할 것:
   {json.dumps(recent_entries, ensure_ascii=False)}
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
    ("사물과 본질", "남들의 평가나 겉모습에 휘둘리지 않고 자기만의 시선으로 사물과 삶의 본질을 직시하는 태도"),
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

    # 오늘 날짜(today_key)를 제외한 과거 기록만 시간순 정렬
    past_dates = sorted([k for k in all_data.keys() if k < today_key and isinstance(all_data[k], dict)])
    
    # 최근 3일치 주제 제외 (연속 및 잦은 중복 방지)
    recent_topics = {all_data[d].get("topic", "") for d in past_dates[-3:]}
    candidate_topics = [t for t in TOPICS if t[0] not in recent_topics] or TOPICS
    topic_name, topic_desc = random.choice(candidate_topics)

    # 최근 45일간 이미 사용된 작품·구절 제외
    recent_entries = [
        f"{all_data[d].get('author', '')} - {all_data[d].get('title', '')}"
        for d in past_dates[-45:]
    ]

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
   - 감상적이거나 낭만적인 미사여구 위주의 글은 배제하고, 자기만의 시선과 주체적 통찰이 담긴 단단한 구절을 고를 것.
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
