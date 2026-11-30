"""Exercise registered actions, including collisions, against a recording Lua API."""
import os,shutil,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

class ShortcutTests(unittest.TestCase):
    def test_standard_hyprland_shortcuts_and_shell_aliases(self):
        if not shutil.which('lua'):self.skipTest('Lua unavailable')
        script=r'''
local calls={}
local function branch(path)
 return setmetatable({}, {__index=function(_,key)return branch(path..'.'..key)end,
 __call=function(_,arg)return {name=path,arg=arg}end})
end
hl={dsp=branch('dsp'),monitor=function()end,config=function()end,curve=function()end,animation=function()end,on=function()end}
hl.bind=function(key,action,options)
 assert(not calls[key], 'duplicate shortcut: '..key); calls[key]=action
end
dofile(arg[1])
assert(calls['SUPER + Q'].name=='dsp.exec_cmd' and calls['SUPER + Q'].arg=='kitty')
assert(calls['SUPER + Return'].arg=='kitty')
assert(calls['SUPER + C'].name=='dsp.window.close')
assert(calls['SUPER + R'].arg=='launch-test' and calls['SUPER + SPACE'].arg=='launch-test')
assert(calls['SUPER + M'].arg=='session-test')
assert(calls['SUPER + F1'].arg=='shortcuts-test')
assert(calls['SUPER + P'].name=='dsp.window.pseudo')
assert(calls['SUPER + J'].arg=='togglesplit')
assert(calls['SUPER + S'].name=='dsp.workspace.toggle_special')
assert(calls['SUPER + SHIFT + S'].arg.workspace=='special:magic')
assert(calls['SUPER + 0'].arg.workspace==10)
assert(calls['SUPER + SHIFT + 0'].arg.workspace==10)
assert(calls['SUPER + mouse_up'].arg.workspace=='e-1')
assert(calls['XF86AudioMute'].arg=='wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle')
print('SHORTCUTS_PASS')
'''
        env={**os.environ,'NOTHING_SHELL_LAUNCHER_COMMAND':'launch-test','NOTHING_SHELL_SESSION_COMMAND':'session-test','NOTHING_SHELL_SHORTCUTS_COMMAND':'shortcuts-test'}
        result=subprocess.run(['lua','-',str(ROOT/'hypr/hyprland.lua')],input=script,text=True,capture_output=True,env=env,timeout=10)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('SHORTCUTS_PASS',result.stdout)
