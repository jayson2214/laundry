"""두 순서도를 합친 세탁 판단 규칙 (AI와 무관한 순수 로직)."""

COLORS = ["밝은색", "어두운색", "붉은색"]
MATERIALS = ["면", "합성섬유", "울", "니트", "실크", "기타/모름"]
BLEED = ["낮음", "중간", "높음"]
LABEL_WASH = ["확인 안 됨", "40도 이상 가능", "30도 이하", "손세탁", "물세탁 불가"]
LABEL_DRYER = ["확인 안 됨", "가능", "저온만 가능", "불가"]

SPECIAL = {"울", "니트", "실크"}              # 열 민감도 높음
MEDIUM = {"합성섬유", "기타/모름"}             # 열 민감도 중간

# 코스 이름: (물 온도·탈수, 건조 방법)
COURSES = {
    "물세탁 금지": ("집에서 빨지 말고 세탁소에 맡기기", "-"),
    "울/섬세 코스": ("세탁망 사용, 냉수, 약탈수", "자연 건조 (건조기 금지)"),
    "섬세/저온 코스": ("냉수~30도, 약하게", "자연 건조 또는 저온 건조"),
    "표준 코스(미온수)": ("미온수(30~40도)", "건조기 사용"),
    "표준 코스(냉수)": ("냉수", "자연 건조"),
}


def color_group(item):
    """이염 위험이 높거나 붉은색이면 단독, 나머지는 색으로 분리."""
    if item["색상"] == "붉은색" or item["이염 위험"] == "높음":
        return "단독 세탁"
    if item["색상"] == "어두운색" or item["이염 위험"] == "중간":
        return "어두운 옷"
    return "밝은 옷"


def course(item):
    """(코스 이름, 건조 방법). 위에서부터 먼저 맞는 규칙을 적용한다."""
    wash, dryer = item["라벨 세탁"], item["라벨 건조기"]

    if wash == "물세탁 불가":
        name = "물세탁 금지"
    elif item["소재"] in SPECIAL or wash == "손세탁":
        name = "울/섬세 코스"
    elif item["소재"] in MEDIUM or item["이염 위험"] == "높음":
        name = "섬세/저온 코스"
    elif wash == "40도 이상 가능" and dryer == "가능":
        name = "표준 코스(미온수)"
    else:  # 라벨을 못 읽었으면 안전한 쪽
        name = "표준 코스(냉수)"

    dry = COURSES[name][1]
    # 라벨의 금지 표시는 항상 우선
    if name == "섬세/저온 코스":
        if dryer == "불가":
            dry = "자연 건조 (건조기 금지)"
        elif dryer == "확인 안 됨":
            dry = "자연 건조"
    return name, dry


def plan(items):
    """같이 돌릴 수 있는 옷끼리 묶는다. 단독 세탁 대상은 한 벌씩."""
    loads = {}
    for i, item in enumerate(items):
        group = color_group(item)
        name, dry = course(item)
        alone = i if group == "단독 세탁" and name != "물세탁 금지" else None
        if name == "물세탁 금지":
            group = "세탁소"
        key = (group, name, dry, alone)
        loads.setdefault(key, []).append(item["이름"])
    return [
        {"그룹": g, "코스": n, "세탁": COURSES[n][0], "건조": d, "옷": names}
        for (g, n, d, _), names in loads.items()
    ]
