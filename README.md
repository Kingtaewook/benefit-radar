# 🎁 체험단 · 지원금 레이더

김태욱님 맞춤 **체험단·청년 지원금 자동 수집 대시보드**입니다.
매일 07:30(KST) GitHub Actions가 실제 사이트를 다시 긁어 `data/radar.json`을 갱신하고,
GitHub Pages 대시보드(`index.html`)가 그 데이터를 그대로 보여 줍니다.

- 대시보드: https://kingtaewook.github.io/benefit-radar/
- 데이터: [`data/radar.json`](data/radar.json) (마지막 수집 시각 포함)

## 무엇을 모으나

| 구분 | 기준 |
| --- | --- |
| 🎁 체험단 | **택배(배송형) 제품 체험단** 중 **IT·가전 / 생활용품**. 맛집·방문형·식품·뷰티는 걸러냅니다. |
| 💰 지원금 | **1996년생(만 30세) 청년 · 군인(장병)** 대상 정책·수당·적금·주거·취업 혜택 |

## 출처 (모두 공개 페이지, 실제 수집만)

| 출처 | 쓰는 곳 | 비고 |
| --- | --- | --- |
| [아싸뷰](https://www.assaview.co.kr/campaign_list.php?type=product) | 체험단 | 제품 캠페인, 마감일시 절대값 제공 |
| [리뷰플레이스](https://www.reviewplace.co.kr/pr/?ct1=제품&ct2=디지털) | 체험단 | 제품 > 디지털 / 생활 카테고리 |
| [모두의체험단](https://modan.kr/campaigns?category=delivery) | 체험단 | 배송 카테고리, D-day 표기 |
| [리뷰노트](https://www.reviewnote.co.kr/campaigns) | 체험단 | 배송형 캠페인 |
| [온통청년](https://www.youthcenter.go.kr/youthPolicy/ythPlcyTotalSearch) | 지원금 | 청년정책 통합검색 공개 API (인기순·군인 특화·최신) |

한 출처가 막히면 그 출처만 실패로 표시하고 나머지로 계속 채웁니다(`sources[].ok` 참고).

## 구조

```
index.html                  모바일 대시보드 (탭 · 검색 · 분야 필터 · 마감임박순)
data/radar.json             수집 결과 (Actions가 매일 커밋)
scripts/fetch_radar.py       수집기 (출처별 파서 + 키워드 분류)
.github/workflows/daily-radar.yml   매일 07:30 KST + 수동 실행
```

## 필터 바꾸기

`scripts/fetch_radar.py`의 `IT_WORDS` / `LIFE_WORDS` / `EXCLUDE_WORDS`(체험단),
`BENEFIT_WORDS`(지원금) 목록을 고치면 다음 수집부터 반영됩니다.
`BIRTH_YEAR`로 나이 조건도 조정합니다.

## 직접 돌려 보기

```bash
pip install -r requirements.txt
python scripts/fetch_radar.py
```

수집된 항목이 0건이면 스크립트가 실패 코드로 끝나 Actions가 빨간불이 됩니다(빈 화면 방지).
