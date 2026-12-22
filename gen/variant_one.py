"""Text changes for the merged edition (out/one): every pack is inside one datapack, so nothing may say another
datapack is needed (2026-12-15 user request). Applied as exact substring replacements to every text file of the
merged datapack and to the resource pack's lang files of that edition (longest first)."""

ONE_TEXT = {
    "다른 데이터팩이 필요한 모드": "VS 플레이어 · VS 언데드",
    "점령전 데이터팩 필요 · ": "",
    "감염 데이터팩 필요 · ": "",
    "TINP_Bomb 데이터팩 필요 · ": "",
    "폭탄전 데이터팩 필요 · ": "",
    "VS 언데드 데이터팩 필요 · ": "",
    " · VS 언데드 데이터팩 필요": "",
    " (봇 데이터팩 필요)": "",
    "(봇 데이터팩 필요)": "",
    " (봇 팩 필요)": "",
    ", 모드 팩 필요": "",
    " (모드 팩 필요)": "",
    # messages for a missing pack (never true in the merged edition, but no "another datapack" text at all)
    "There Is No Player 데이터팩이 필요해요": "맵 데이터를 불러오는 중이에요 · 잠시 뒤 다시 해 주세요",
    "근접 점령전은 TINP_Conquest 데이터팩이 있어야 해요": "지금은 근접 점령전을 시작할 수 없어요",
    "점령전은 TINP_Conquest 데이터팩이 있어야 해요": "지금은 점령전을 시작할 수 없어요",
    "돌파전은 TINP_Bomb 데이터팩이 있어야 해요": "지금은 돌파전을 시작할 수 없어요",
    "VS 언데드 상점은 TINP_Defense 데이터팩이 있어야 해요": "지금은 VS 언데드 상점을 열 수 없어요",
    "VS 언데드는 TINP_Defense 데이터팩이 있어야 해요": "지금은 VS 언데드를 시작할 수 없어요",
    "VS 플레이어는 TINP_Infection 데이터팩이 있어야 해요": "지금은 VS 플레이어를 시작할 수 없어요",
    "로비는 모드 데이터팩이 있어야 해요": "지금은 로비로 갈 수 없어요",
    "봇은 TINP_Bot 데이터팩이 있어야 해요": "지금은 봇 설정을 열 수 없어요",
}
