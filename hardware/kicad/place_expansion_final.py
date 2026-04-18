# Copy and paste THIS ENTIRE BLOCK into KiCad's Scripting Console (Tools → Scripting Console)
# Then press ENTER once to execute

import pcbnew

board = pcbnew.GetBoard()


def mm(m):
    return int(m * 1000000)


for ref, x, y in [("J5", 90, 5), ("J7", 110, 5), ("J6", 130, 5)]:
    for module in board.GetModules():
        if module.GetReference() == ref:
            module.SetPosition(pcbnew.wxPoint(mm(x), mm(58 - y)))
            print(f"{ref} placed at ({x}mm, {y}mm)")
            break
board.Modify()
pcbnew.Refresh()
print("Done! Check bottom edge for J5, J7, J6 headers.")
