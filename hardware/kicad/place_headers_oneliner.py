import pcbnew

board = pcbnew.GetBoard()
[
    board.FindModuleByReference(r).SetPosition(pcbnew.wxPoint(int(x * 1e6), int((58 - y) * 1e6)))
    for r, x, y in [("J5", 90, 5), ("J7", 110, 5), ("J6", 130, 5)]
    if board.FindModuleByReference(r)
]
