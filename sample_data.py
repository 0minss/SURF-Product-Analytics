"""대시보드와 테스트용 가상 로그. 실제 회원의 행동을 옮긴 값이 아니다."""
from __future__ import annotations

import random

import pandas as pd

P = "event_properties."


def make_sample(seed: int = 7, members: int = 30, days: int = 21) -> pd.DataFrame:
    rng, rows = random.Random(seed), []
    start = pd.Timestamp("2030-01-01", tz="Asia/Seoul")

    def add(when, event, device, user=None, page="/", path=None, domain="www.tavesurf.site", **props):
        rows.append({"uuid": f"evt-{len(rows):06d}", "event_time": when.tz_convert("UTC").strftime("%Y-%m-%d %H:%M:%S.%f"),
                     "event_type": event, "user_id": user, "device_id": device, P + "page_name": page,
                     P + "[Amplitude] Page Path": path or page, P + "[Amplitude] Page Domain": domain,
                     **{P + k: v for k, v in props.items()}})

    for m in range(members):
        device, user = f"sample-device-{m}", f"sample-member-{m}"
        t = start + pd.Timedelta(minutes=rng.randint(0, 60 * 24 * 3))
        for step, keep in [("click_login_kakao", 1), ("view_signup_page", .8), ("input_signup_field", .85), ("submit_signup_form", .9)]:
            if rng.random() > keep:
                break
            add(t, step, device, page="/login" if step == "click_login_kakao" else "/onboarding")
            t += pd.Timedelta(seconds=rng.randint(5, 60))
        else:
            habit = rng.uniform(.1, .7)
            for d in range(days):
                if rng.random() > habit:
                    continue
                t = start + pd.Timedelta(days=d, minutes=rng.randint(480, 1400))
                add(t, "session_start", device, user)
                pages = ["/"] + rng.choices(["/board/1", "/board/1/post/3", "/calendar", "/mypage", "/member/search"], k=3)
                for here, following in zip(pages, pages[1:] + ["/"]):
                    ms = int(rng.lognormvariate(8.3, 1))
                    t += pd.Timedelta(milliseconds=ms)
                    # 실제 수집 방식처럼 페이지를 떠난 뒤 기록되어 자동 경로는 다음 페이지를 가리킨다
                    add(t, "dwell_time", device, user, page=here, path=following, dwell_time_ms=ms)
                if rng.random() < .3:
                    add(t, "like", device, user, page="/board/1/post/3")
    for i in range(40):
        add(start + pd.Timedelta(hours=i), "dwell_time", "sample-dev", "sample-developer", domain="localhost", dwell_time_ms=900)
    df = pd.DataFrame(rows)
    return pd.concat([df, df.sample(frac=.1, random_state=seed)], ignore_index=True)
