# Simple KiCad Scripting Console Commands
# Copy and paste EACH LINE SEPARATELY into the Scripting Console (Tools → Scripting Console)
# Press ENTER after each line

import pcbnew

board = pcbnew.GetBoard()


def mm(m):
    return int(m * 1000000)


# Place J5 (PMOD #1) at 90mm from left, 5mm from bottom
for module in board.GetModules():
    if module.GetReference() == "J5":
        module.SetPosition(pcbnew.wxPoint(mm(90), mm(58 - 5)))
        print("J5 placed at (90,5) mm")
        break
# Place J7 (PMOD #2) at 110mm from left, 5mm from bottom
for module in board.GetModules():
    if module.GetReference() == "J7":
        module.SetPosition(pcbnew.wxPoint(mm(110), mm(58 - 5)))
        print("J7 placed at (110,5) mm")
        break
# Place J6 (RPi Header) at 130mm from left, 5mm from bottom
for module in board.GetModules():
    if module.GetReference() == "J6":
        module.SetPosition(pcbnew.wxPoint(mm(130), mm(58 - 5)))
        print("J6 placed at (130,5) mm")
        break
board.Modify()
pcbnew.Refresh()
print("Done! Check bottom edge for J5, J7, J6 headers.")
