import pcbnew


def mm(m):
    return int(m * 1000000)


board = pcbnew.GetBoard()
for ref, x, y in [("J5", 90, 5), ("J7", 110, 5), ("J6", 130, 5)]:
    for m in board.GetModules():
        if m.GetReference() == ref:
            m.SetPosition(pcbnew.wxPoint(mm(x), mm(58 - y)))
            print(f"{ref} placed")
            break
board.Modify()
pcbnew.Refresh()
