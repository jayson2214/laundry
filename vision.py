"""사진에서 옷의 속성을 읽어 오는 부분 (Google Gemini API)."""
import io
import os
from typing import Literal

from google import genai
from google.genai import types
from PIL import Image, ImageOps
from pydantic import BaseModel

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")

PROMPT = """첫 번째 사진은 세탁할 옷 한 벌이다. 두 번째 사진이 있으면 그 옷의 세탁 라벨이다.
- 이름: 짧은 한국어 이름 (예: 빨간 후드티)
- 색상: 붉은색 계열이면 '붉은색', 흰색·파스텔이면 '밝은색', 나머지는 '어두운색'
- 소재: 라벨의 혼용률이 보이면 그것을 따르고, 없으면 겉모습으로 추정. 모르면 '기타/모름'
- 이염_위험: 진한 원색·새 데님 등은 '높음', 검정·남색 등은 '중간', 흰색·밝은 색은 '낮음'
- 라벨_세탁, 라벨_건조기: 라벨 사진에서 실제로 읽은 기호만 반영. 라벨 사진이 없거나 흐리면 '확인 안 됨'. 추측하지 말 것."""


class Garment(BaseModel):
    이름: str
    색상: Literal["밝은색", "어두운색", "붉은색"]
    소재: Literal["면", "합성섬유", "울", "니트", "실크", "기타/모름"]
    이염_위험: Literal["낮음", "중간", "높음"]
    라벨_세탁: Literal["확인 안 됨", "40도 이상 가능", "30도 이하", "손세탁", "물세탁 불가"]
    라벨_건조기: Literal["확인 안 됨", "가능", "저온만 가능", "불가"]


def _image_part(data: bytes) -> types.Part:
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    img.thumbnail((1568, 1568))  # 전송량 절약
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return types.Part.from_bytes(data=buf.getvalue(), mime_type="image/jpeg")


def analyze(api_key: str, clothes: bytes, label: bytes | None = None) -> dict:
    contents = [_image_part(clothes)]
    if label:
        contents.append(_image_part(label))
    contents.append(PROMPT)

    with genai.Client(api_key=api_key) as client:
        response = client.models.generate_content(
            model=MODEL, contents=contents,
            config={"response_mime_type": "application/json",
                    "response_json_schema": Garment.model_json_schema()},
        )
    if not response.text:
        raise ValueError("사진을 분석하지 못했습니다. 다른 사진으로 시도해 주세요.")
    result = Garment.model_validate_json(response.text).model_dump()
    if not label:  # 라벨 사진이 없으면 라벨 항목은 비워 둔다
        result["라벨_세탁"] = result["라벨_건조기"] = "확인 안 됨"
    return {k.replace("_", " "): v for k, v in result.items()}
