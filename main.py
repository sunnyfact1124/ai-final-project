# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import sys
from datetime import date, timedelta

import config
from matplotlib.font_manager import FontProperties
import matplotlib.pyplot as plt


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]].strip()
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 출력하다(줄들):
    print("\n".join(줄들))


def 주별_통계_계산하기(남김):
    주별집계 = {}
    for 날짜, _, 값 in 남김:
        주차 = date.fromisoformat(날짜).isocalendar()[:2]
        if 주차 not in 주별집계:
            주별집계[주차] = [0, 0]
        주별집계[주차][0] += 값
        주별집계[주차][1] += 1

    정렬된주차들 = sorted(주별집계)
    if not 정렬된주차들:
        return []

    첫주월요일 = date.fromisocalendar(
        정렬된주차들[0][0], 정렬된주차들[0][1], 1)
    마지막주월요일 = date.fromisocalendar(
        정렬된주차들[-1][0], 정렬된주차들[-1][1], 1)
    전체주수 = (마지막주월요일 - 첫주월요일).days // 7 + 1

    주별통계 = []
    for 주차번호 in range(전체주수):
        주월요일 = 첫주월요일 + timedelta(weeks=주차번호)
        연도, 주, _ = 주월요일.isocalendar()
        주간합계, 주간건수 = 주별집계.get((연도, 주), (0, 0))
        주간평균 = 주간합계 / 주간건수 if 주간건수 else 0
        주별통계.append((
            주차번호 + 1,
            주월요일,
            주월요일 + timedelta(days=6),
            주간합계,
            주간건수,
            주간평균,
        ))
    return 주별통계


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]

    합계 = {}
    건수 = {}
    최대 = {}
    전체합 = 0

    for _, 분류, 값 in 남김:
        합계[분류] = 합계.get(분류, 0) + 값
        건수[분류] = 건수.get(분류, 0) + 1
        최대[분류] = max(최대.get(분류, 값), 값)
        전체합 += 값

    출력줄들 = []
    for 제목, 집계, 표시단위 in (
        ("[분류별 합계]", 합계, 단위),
        ("[분류별 건수]", 건수, "건"),
        ("[분류별 최댓값]", 최대, 단위),
    ):
        출력줄들.extend(["", 제목])
        for 분류 in sorted(집계, key=lambda k: -집계[k]):
            출력줄들.append("  %-12s %10s %s" % (
                분류, format(집계[분류], ","), 표시단위))

    if 남김:
        출력줄들.extend([
            "",
            "전체 평균: %.1f %s" % (전체합 / len(남김), 단위),
        ])
    else:
        출력줄들.extend(["", "전체 평균: 분석할 행이 없습니다"])

    출력줄들.extend(["", "[주별 소비 합계와 1회 평균]"])
    for 주차번호, _, _, 주간합계, 주간건수, 주간평균 in 주별_통계_계산하기(남김):
        출력줄들.append(
            "  W%02d 총액 %s %s / %d건 / 1회 평균 %.1f %s"
            % (주차번호, format(주간합계, ","), 단위,
               주간건수, 주간평균, 단위))
    출력하다(출력줄들)


def 그래프_생성(남김, 설정):
    """주별 1회 평균 소비 금액 막대그래프를 표시한다."""
    주별통계 = 주별_통계_계산하기(남김)
    그래프폭 = max(10, len(주별통계) * 1.5)
    그림, 축 = plt.subplots(figsize=(그래프폭, 6))
    한글폰트 = FontProperties(family="Malgun Gothic")

    if 주별통계:
        positions = list(range(len(주별통계)))
        periods = [
            "%s~%s" % (시작.strftime("%Y.%m.%d"), 끝.strftime("%Y.%m.%d"))
            for _, 시작, 끝, _, _, _ in 주별통계
        ]
        averages = [주간평균 for _, _, _, _, _, 주간평균 in 주별통계]
        축.bar(positions, averages, color="steelblue")
        축.set_xticks(positions)
        축.set_xticklabels(periods, rotation=45, ha="right")
    else:
        축.text(
            0.5, 0.5, "분석할 소비 기록이 없습니다",
            ha="center", va="center", transform=축.transAxes,
            fontproperties=한글폰트)

    축.set_xlabel("기간별 1회 평균 소비 금액", fontproperties=한글폰트)
    축.set_ylabel("소비 금액", fontproperties=한글폰트)
    그림.tight_layout()
    plt.show()


def main():
    if len(sys.argv) >= 2:
        이름 = sys.argv[1]
    else:
        이름 = config.사용할_도메인
    설정 = config.DOMAINS[이름]

    행들 = 읽기(설정["파일"])
    남김, 버림 = 정제(행들, 설정)

    출력하다([
        "=== %s 분석 ===" % 설정["이름"],
        "읽은 행 수: %d" % len(행들),
        "분석할 행 수: %d" % len(남김),
        "버린 행 수: %d  (%s)" % (
            sum(버림.values()),
            " · ".join("%s %d" % (k, v) for k, v in 버림.items())),
    ])

    분석하고_출력하기(남김, 설정)
    그래프_생성(남김, 설정)


if __name__ == "__main__":
    main()
