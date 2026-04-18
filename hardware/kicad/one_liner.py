import pcbnew

board = pcbnew.GetBoard()


def m(m):
    return int(m * 1000000)


for r, x, y in [("J5", 90, 5), ("J7", 110, 5), ("J6", 130, 5)]:
    for mo in board.GetModules():
        if mo.GetReference() == r:
            mo.SetPosition(pcbnew.wxPoint(m(x), m(58 - y)))
            print(r, "placed")
            break
board.Modify()
pcbnew.Refresh()
