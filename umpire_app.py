import streamlit as st
import pandas as pd

# =====================
# 定義
# =====================

RANK_ORDER = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}

RANK_MEANING = {
    "A": "認定審判員一種",
    "B": "認定審判員二種",
    "C": "認定審判員三種（球審経験あり）",
    "D": "認定審判員三種（一塁審 or 二塁審経験あり）",
    "E": "認定審判員三種（三塁審経験あり or 未経験）",
}

POSSIBLE_POSITIONS = {
    "A": ["球審", "一塁審", "二塁審", "三塁審"],
    "B": ["球審", "一塁審", "二塁審", "三塁審"],
    "C": ["球審", "一塁審", "二塁審"],
    "D": ["一塁審", "二塁審"],
    "E": ["三塁審"],
}

# =====================
# UI
# =====================

st.title("⚾ ソフトボール審判シフト表作成")

game_count = st.number_input("試合数", 1, 10, 3)
member_count = st.number_input("参加審判員人数", 4, 20, 6)

st.markdown("### 審判員名簿")

members = []
for i in range(member_count):
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input("名前", key=f"name{i}")
    with col2:
        rank = st.selectbox(
            "経験値",
            ["A", "B", "C", "D", "E"],
            key=f"rank{i}",
        )

    members.append(
        {
            "name": name if name else f"審判{i+1}",
            "rank": rank,
            "games": 0,
            "plate_count": 0,
            "last_role": None,
        }
    )

# =====================
# シフト作成
# =====================

if st.button("シフト作成"):
    schedule = []
    logs = []

    plate_members = [
        m for m in members if "球審" in POSSIBLE_POSITIONS[m["rank"]]
    ]

    if len(plate_members) == 0:
        st.error("球審可能な審判員がいません（A〜Cが必要）")
        st.stop()

    extra_plate_needed = max(0, game_count - len(plate_members))

    for g in range(game_count):
        game = {"試合": g + 1}
        assigned = []

        # -----------------
        # 球審
        # -----------------
        plate_candidates = [
            m
            for m in plate_members
            if m["plate_count"] < (2 if extra_plate_needed > 0 else 1)
            and m["last_role"] in [None, "副審", "控え"]
        ]

        if plate_candidates:
            reason = "通常条件"
        else:
            plate_candidates = [
                m
                for m in plate_members
                if m["plate_count"] < (2 if extra_plate_needed > 0 else 1)
            ]
            if plate_candidates:
                reason = "直前役割条件を緩和"
                logs.append(f"第{g+1}試合：球審条件緩和（直前役割）")
            else:
                plate_candidates = plate_members[:]
                reason = "球審回数制限を緩和"
                logs.append(f"第{g+1}試合：球審条件緩和（回数制限）")

        # ★ 経験値絶対優先
        if reason == "通常条件":
            plate_candidates.sort(
                key=lambda x: (
                    x["plate_count"],
                    x["games"],
                    -RANK_ORDER[x["rank"]],
                )
            )
        else:
            plate_candidates.sort(
                key=lambda x: (
                    -RANK_ORDER[x["rank"]],
                    x["plate_count"],
                    x["games"],
                )
            )

        plate = plate_candidates[0]
        plate["plate_count"] += 1
        plate["games"] += 1
        plate["last_role"] = "球審"
        game["球審"] = plate["name"]

        assigned.append(plate)

        # -----------------
        # 一塁・二塁・三塁
        # -----------------
        for pos in ["一塁審", "二塁審", "三塁審"]:
            candidates = [
                m
                for m in members
                if m not in assigned
                and pos in POSSIBLE_POSITIONS[m["rank"]]
            ]
            candidates.sort(
                key=lambda x: (x["games"], RANK_ORDER[x["rank"]])
            )
            chosen = candidates[0]
            chosen["games"] += 1
            chosen["last_role"] = pos
            game[pos] = chosen["name"]
            assigned.append(chosen)

        # -----------------
        # 副審・控え
        # -----------------
        rest = [m for m in members if m not in assigned]
        game["副審"] = rest[0]["name"]
        game["控え"] = rest[1]["name"]
        rest[0]["last_role"] = "副審"
        rest[1]["last_role"] = "控え"

        schedule.append(game)

    # =====================
    # 出力
    # =====================

    st.subheader("📋 シフト表")
    st.dataframe(pd.DataFrame(schedule), use_container_width=True)

    st.subheader("📊 審判員別 出場状況")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "審判員": m["name"],
                    "経験値": m["rank"],
                    "意味": RANK_MEANING[m["rank"]],
                    "出場試合数": m["games"],
                    "球審回数": m["plate_count"],
                }
                for m in members
            ]
        ),
        use_container_width=True,
    )

    double_plate = [m["name"] for m in members if m["plate_count"] == 2]
    if double_plate:
        st.warning(
            "⚠️ 球審可能人数が不足しているため、以下の審判員が1日2回球審を担当しています：\n"
            + "・" + "、".join(double_plate)
        )

    if logs:
        st.subheader("⚠️ 条件緩和ログ")
        for log in logs:
            st.write(log)
