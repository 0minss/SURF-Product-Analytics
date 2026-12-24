# 이벤트 설계 요약

프론트엔드 이벤트는 `행동_대상`, 백엔드 이벤트는 `대상.행동` 형식을 기본으로 삼았다. 이름만 보고도 화면에서 발생한 행동인지 서버 처리 결과인지 구분하기 위해서다.

## 화면별 주요 이벤트

| 단계 | 화면 | 프론트엔드 | 백엔드 |
|---|---|---|---|
| MVP1 | 일정 | `view_schedule`, `click_calendar_date`, `submit_schedule` | - |
| MVP1 | 공지 | `view_notice_list`, `click_notice_item`, `search_notice` | `notice_open` |
| MVP2 | 게시글 | `view_post_detail`, `click_post_submit` | `post.create` |
| MVP2 | 댓글 | `enter_comment_input`, `click_comment_submit` | `comment.create` |
| MVP2 | 반응 | `click_post_like`, `click_scrap_add` | `post.like_add`, `scrap.add` |
| MVP3 | 회원·쪽지 | `member_click`, `letter_send` | - |
| MVP4 | 알림·프로필 | `notification_click`, `notification_read`, `profile_save` | - |

## 모든 화면에 적용하는 이벤트

| 이벤트 | 속성 | 용도 |
|---|---|---|
| `dwell_time` | 화면 이름, 체류 시간(ms) | 화면별 이용 시간 |
| `time_to_first_action` | 화면 이름, 첫 행동까지 걸린 시간(ms) | 화면 이해와 탐색 속도 |
| `api_result` | 결과, HTTP 상태, `request_id` | 화면 행동과 서버 처리 연결 |
| `api_error` | 오류 코드, `request_id` | 실패 원인 확인 |

제목·본문·검색어 입력 이벤트에는 글자 수를 기록하도록 설계했다. MVP1의 전체 속성은 [로그 정의서](../materials/event-log-spec.pdf)에서 확인할 수 있다.
