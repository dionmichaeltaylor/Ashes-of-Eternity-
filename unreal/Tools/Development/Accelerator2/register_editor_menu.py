"""Optional Unreal editor menu registration. Run explicitly in editor Python.
No changes to .uproject; menu is session-local. Set report/plan paths in environment.
"""
import os,sys
from pathlib import Path
import unreal
def main():
    here=str(Path(__file__).resolve().parent)
    menus=unreal.ToolMenus.get()
    mainmenu=menus.extend_menu("LevelEditor.MainMenu")
    # Unique submenu prevents mixing with existing Claude tools.
    submenu=mainmenu.add_sub_menu("AOEAccelerator2","AOEAccelerator2","AOEAccelerator2.Menu","AOE Accelerator","Staging and inventory only")
    for name,label,script,apply in [
        ("AOEInventory","Read-only asset inventory","unreal_inventory.py",False),
        ("AOEDryRun","Validate staged import plan (dry-run)","unreal_stage_import.py",False)]:
        entry=unreal.ToolMenuEntry(name=name,type=unreal.MultiBlockType.MENU_ENTRY)
        entry.set_label(label)
        command="import os, runpy; os.environ['AOE_IMPORT_APPLY']='NO'; runpy.run_path("+repr(str(Path(here)/script))+", run_name='__main__')"
        entry.set_string_command(unreal.ToolMenuStringCommandType.PYTHON,"",command)
        submenu.add_menu_entry("AOE",entry)
    menus.refresh_all_widgets()
    unreal.log("AOE Accelerator menu registered. Apply import explicitly from Python only.")
if __name__=="__main__":main()
