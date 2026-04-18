import pcbnew

board = pcbnew.GetBoard()


def mm(m):
    return int(m * 1000000)


for ref, x, y in [("J5", 90, 5), ("J7", 110, 5), ("J6", 130, 5)]:
    module = board.FindModuleByReference(ref)
    if module:
        module.SetPosition(pcbnew.wxPoint(mm(x), mm(58 - y)))
        print(f"{ref} placed")
    else:
        print(f"{ref} not found")
board.Modify()
pcbnew.Refresh()
