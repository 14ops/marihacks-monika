import pcbnew


def mm(mm):
    return int(mm * 1000000)


board = pcbnew.GetBoard()
for m in board.GetModules():
    if m.GetReference() == "J5":
        m.SetPosition(pcbnew.wxPoint(mm(90), mm(58 - 5)))
        print("J5 placed")
    elif m.GetReference() == "J7":
        m.SetPosition(pcbnew.wxPoint(mm(110), mm(58 - 5)))
        print("J7 placed")
    elif m.GetReference() == "J6":
        m.SetPosition(pcbnew.wxPoint(mm(130), mm(58 - 5)))
        print("J6 placed")
board.Modify()
pcbnew.Refresh()
print("Expansion headers placed!")
