# SURF — 이벤트 로그 설계부터 앱스토어 출시까지

[![App Store](https://img.shields.io/badge/App_Store-출시-0D96F6?style=flat-square&logo=appstore&logoColor=white)](https://apps.apple.com/kr/app/id6764607013)
[![Google Play](https://img.shields.io/badge/Google_Play-출시-414141?style=flat-square&logo=googleplay&logoColor=white)](https://play.google.com/store/apps/details?id=site.tavesurf.mobile)
![Amplitude](https://img.shields.io/badge/Amplitude-1E61F0?style=flat-square)
![Python](https://img.shields.io/badge/Python-346D9D?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)

**SURF**는 IT 연합동아리 TAVE의 공식 앱이다. TAVE Makers의 **데이터 분석 담당**으로 MVP 단계부터 팀에 참여해 이벤트 로그를 설계하고, Amplitude 데이터 파이프라인과 관리자 대시보드를 구현했다. 팀은 베타 운영을 거쳐 **App Store와 Google Play에 앱을 정식 출시**했다.

![App Store에 등록된 SURF 화면](figures/app_store.jpg)

| 구분 | 내용 |
|---|---|
| 서비스 | 공지·게시판, 일정, 회원 주소록, 쪽지, 활동 점수, 알림 |
| 활동 기간 | 2025.09 ~ 2026.08 · TAVE Makers |
| 담당 | 이벤트 로그 설계, 지표 기준 수립, 데이터 수집·정제, 대시보드 구현, 사용자 행동 분석 |
| 팀 | 기획, 디자인, 프론트엔드, 백엔드, 데이터 분석 |
| 출시 | [App Store](https://apps.apple.com/kr/app/id6764607013) 2026-09-01 · [Google Play](https://play.google.com/store/apps/details?id=site.tavesurf.mobile) |

## 핵심 성과

| 성과 | 내용 |
|---|---|
| **정식 출시** | MVP 설계부터 베타 운영까지 참여한 서비스를 iOS·Android 앱으로 출시 |
| **베타 가입자 약 90명** | TAVE 회원을 대상으로 운영하며 실제 사용 로그 확보 |
| **이벤트 체계 구축** | MVP 1~4단계의 화면 행동과 서버 처리 이벤트 정의 |
| **실사용 이벤트 11,130건 분석** | 원본 13,989건에서 중복 1,747건을 제거하고 운영 로그 분리 |
| **가입 전환율 73.8%** | Amplitude 퍼널에서 가입 화면 진입 42명 중 31명이 제출까지 완료 |
| **체류 시간 보정** | 글쓰기 화면의 중앙값을 3.8초에서 17.9초로 바로잡아 실제 이용 행동 확인 |

## 1. 문제 정의

TAVE의 공지, 일정, 회원 정보는 여러 채널에 흩어져 있었다. 회원은 필요한 정보를 찾기 어려웠고, 운영진은 출석과 문의를 수작업으로 관리했다. 팀은 이 과정을 하나의 앱으로 모으기로 했다.

![SURF 서비스 발표자료: 문제 분석, 서비스 요약, 운영 계획, 해결 방안](figures/presentation.jpg)

*SURF 서비스 발표자료 중 문제 분석, 서비스 요약, 운영 계획, 해결 방안. [전체 30쪽 보기](https://youngmin-data-portfolio.dataenginerring22.chatgpt.site/projects/surf)*

데이터 분석에서는 다음 질문에 답할 수 있어야 했다.

- 회원은 어떤 기능에 시간을 쓰는가?
- 가입 과정의 어느 단계에서 이동이 줄어드는가?
- 버튼을 누른 행동이 실제 저장까지 이어졌는가?

## 2. 기획부터 출시까지

| 시기 | 팀의 진행 과정 | 데이터 분석 작업 |
|---|---|---|
| 2025.08–09 | 기획, 와이어프레임, 개발 시작 | MVP1 일정·공지 로그 설계 |
| 2025.10 | MVP2 개발 | 게시글·회원 기능의 프론트엔드·백엔드 이벤트 정의 |
| 2026.01–02 | 베타 운영 | Amplitude 로그 수집, 파싱 기준 통합, 대시보드 구현 |
| 2026.04–08 | 스토어 출시 준비 | 대시보드 화면별 해석 가이드 정리 |
| 2026.09 | App Store 정식 출시 | 설계한 분석 체계를 포트폴리오로 공개 |

## 3. 이벤트 로그 설계

기능명세서의 화면을 사용자 행동 단위로 나눈 뒤 이벤트 이름, 발생 시점, 필수 속성, 데이터 유형을 정했다.

![MVP1 데이터 로그 정의서](figures/event_spec.png)

*직접 작성한 MVP1 로그 정의서 일부. [전체 문서](materials/event-log-spec.pdf)*

| 사용자 행동 | 이벤트 | 답할 수 있는 질문 |
|---|---|---|
| 공지 클릭 | `click_notice_item` | 어느 위치의 공지를 많이 여는가? |
| 가입 정보 입력 | `input_signup_field` | 가입을 시작한 사람이 입력까지 진행하는가? |
| 화면 이탈 | `dwell_time` | 어느 화면에 오래 머무는가? |
| 첫 행동 | `time_to_first_action` | 화면에 들어와 얼마나 빨리 행동하는가? |

화면에서 누른 행동은 **Attempt**, 서버가 저장을 마친 기록은 **Success**로 구분했다. 프론트엔드·백엔드 팀과 질의응답을 거쳐 KPI, 사용자 식별, 중복 처리 기준도 하나로 맞췄다.

[이벤트 설계 요약](docs/event_taxonomy.md) · [로그 파싱 기준](docs/parsing_spec.md)

## 4. Amplitude 데이터 파이프라인

```mermaid
flowchart LR
    A[SURF 앱·웹] --> B[Amplitude]
    B --> C[Export API]
    C --> D[KST 변환·중복 제거]
    D --> E[운영 로그 분리]
    E --> F[지표 계산]
    F --> G[관리자 대시보드]
```

Amplitude에 쌓인 이벤트를 Export API로 가져와 분석용 데이터로 정제했다.

![이벤트 정제 과정](figures/data_cleaning.png)

6시간 단위로 나눈 수집 구간의 경계에서 같은 이벤트가 두 번 내려오는 현상을 찾았다. 구간이 겹치지 않게 수정하고 이벤트 고유 ID로 중복을 한 번 더 확인했다. 개발 환경의 기록도 분리해 운영 이벤트 **11,130건**을 분석 대상으로 확정했다.

## 5. Amplitude 분석과 관리자 대시보드

아래 차트와 화면은 모두 **2026-01-22부터 2026-02-18까지 수집한 SURF 베타 로그**로 만들었다.

### 5.1 가입 화면 진입부터 제출까지 73.8%가 이어졌다

![Amplitude 가입 퍼널](figures/amplitude_funnel.png)

*Amplitude 퍼널 차트. `view_signup_page` → `input_signup_field` → `submit_signup_form`, 1일 이내 전환 기준*

| 단계 | 사용자 | 진입 대비 | 이전 단계에서 걸린 시간(중앙값) |
|---|---:|---:|---:|
| 가입 화면 진입 | 42명 | 100% | - |
| 정보 입력 | 34명 | 81.0% | 29초 |
| 가입 제출 | 31명 | 73.8% | 9초 |

정보 입력을 시작한 34명 중 31명(91%)이 제출했다. 입력을 시작한 뒤에는 대부분 가입을 마쳤으므로, 첫 화면에서 입력을 시작하도록 돕는 것이 가입 경험을 개선할 우선 과제다.

### 5.2 홈 다음으로 게시판, 마이페이지, 캘린더를 찾았다

![Amplitude 화면별 이용자 수](figures/amplitude_pages.png)

*Amplitude 화면별 이용자 수. `dwell_time` 이벤트를 `page_name`으로 구분*

로그인·가입 과정을 제외하면 홈을 이용한 사람이 49명으로 가장 많았고, 공지 게시판 23명, 마이페이지와 캘린더 각 21명, 회원 검색 19명이 뒤를 이었다. 공지·일정·회원 정보를 한곳에 모은다는 서비스의 목적과 실제로 찾는 화면이 맞았다.

### 5.3 운영진용 대시보드를 직접 구현했다

운영진이 서비스 상태를 한곳에서 확인할 수 있도록 Streamlit으로 Traffic, KPI, Funnel, Churn, Content, Notice 화면을 만들었다.

![Streamlit 관리자 대시보드의 가입 퍼널](figures/dashboard_funnel.png)

Export 데이터로 다시 계산한 전환율도 74%로 Amplitude 결과와 일치했다. 대시보드는 기기 수를, Amplitude 차트는 고유 사용자 수를 센다.

### 5.4 글쓰기와 회원 검색에 시간을 썼다

![실제 SURF 로그로 계산한 화면별 체류 시간](figures/dashboard_content.png)

글쓰기 화면의 체류 시간 중앙값은 17.9초, 회원 검색은 7.9초였다. 홈은 3.2초로, 다른 기능으로 이동하는 관문 역할을 했다.

이 결과를 얻기 위해 체류 시간이 기록되는 방식부터 확인했다. 이벤트는 화면을 떠날 때 기록되는데, Amplitude가 자동으로 붙인 경로는 이미 이동한 **다음 화면**을 가리켰다. 앱이 직접 기록한 `page_name`을 기준으로 바꾸자 실제로 머문 화면에 시간이 연결됐다.

![보정 전후의 화면별 체류 시간](figures/dwell_by_page.png)

### 5.5 제품에 제안할 수 있는 개선

| 확인한 행동 | 개선 방향 | 확인할 지표 |
|---|---|---|
| 가입 첫 화면에서 입력까지 81% 진행 | 입력 항목과 소요 시간을 먼저 안내 | 화면 진입 → 입력 전환율 |
| 회원 검색에 7.9초 사용 | 자주 찾는 기수·파트 필터를 앞에 배치 | 검색 → 프로필 조회 시간 |
| 글쓰기에 가장 오래 체류 | 임시 저장과 글 양식 제공 | 글쓰기 진입 → 저장 완료율 |

## 6. 담당 역할

- MVP 기능명세서를 바탕으로 프론트엔드·백엔드 이벤트와 속성을 설계했다.
- 개발팀과 KPI, 사용자 식별, 중복 처리 기준을 맞추고 파싱 기준서로 정리했다.
- Amplitude Export API 수집 코드와 Streamlit 관리자 대시보드를 구현했다.
- Amplitude 퍼널과 이용 차트를 구성하고 베타 로그를 검증해 가입 퍼널과 화면별 이용 행동을 분석했다.
- 기획·디자인·개발 팀원과 함께 MVP부터 베타 운영, 스토어 출시 준비까지 참여했다.

## 7. 코드와 실행 방법

Python 3.10 이상에서 Amplitude 인증 정보를 환경변수로 등록해 실행한다.

```bash
python -m pip install -r requirements.txt
export AMPLITUDE_API_KEY=...
export AMPLITUDE_SECRET_KEY=...
streamlit run app.py
```

| 코드 | 내용 |
|---|---|
| [export.py](export.py) | KST 하루를 겹치지 않는 UTC 구간으로 나눠 Amplitude 이벤트 수집 |
| [surf_analytics.py](surf_analytics.py) | 정규화, 중복 제거, 활성 사용자·퍼널·체류 시간 계산 |
| [app.py](app.py) | Streamlit 관리자 대시보드 |
| [tests](tests/test_analytics.py) | 시간대, 중복, 퍼널 순서, 체류 화면 등 15개 항목 점검 |

프로젝트에서 만든 대시보드를 공개용으로 재구성한 코드다. 회원 로그와 인증 정보는 포함하지 않으며, 수치는 비식별 집계 결과다. 베타 가입자 수는 팀 운영 집계다.

## 8. 프로젝트 자료

- [App Store](https://apps.apple.com/kr/app/id6764607013) · [Google Play](https://play.google.com/store/apps/details?id=site.tavesurf.mobile) · [웹 서비스](https://www.tavesurf.site/home)
- [서비스 소개](https://global-onboarding-181119.framer.app/) · [발표자료](https://youngmin-data-portfolio.dataenginerring22.chatgpt.site/projects/surf)
- [TAVE Makers 개발 저장소](https://github.com/Tave-Makers)
