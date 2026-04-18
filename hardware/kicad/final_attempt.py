import pcbnew; board=pcbnew.GetBoard(); def mm(m): return int(m*1000000); m1=board.FindModuleByReference('J5'); m2=board.FindModuleByReference('J7'); m3=board.FindModuleByReference('J6'); 
if m1: m1.SetPosition(pcbnew.wxPoint(mm(90),mm(58-5))); 
if m2: m2.SetPosition(pcbnew.wxPoint(mm(110),mm(58-5))); 
if m3: m3.SetPosition(pcbnew.wxPoint(mm(130),mm(58-5))); 
board.Modify(); pcbnew.Refresh(); print('Headers placed')