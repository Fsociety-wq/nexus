"""Exercise registered actions, including collisions, against a recording Lua API."""
import os,shutil,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

class ShortcutTests(unittest.TestCase):
    def test_standard_hyprland_shortcuts_and_shell_aliases(self):
        if not shutil.which('lua'):self.skipTest('Lua unavailable')
        script=r'''
local calls={}
local opts={}
local function branch(path)
 return setmetatable({}, {__index=function(_,key)return branch(path..'.'..key)end,
 __call=function(_,arg)return {name=path,arg=arg}end})
end
hl={dsp=branch('dsp'),monitor=function()end,config=function()end,curve=function()end,animation=function()end,on=function()end}
hl.bind=function(key,action,options)
 assert(not calls[key], 'duplicate shortcut: '..key); calls[key]=action; opts[key]=options or {}
end
dofile(arg[1])
assert(calls['SUPER + Q'].name=='dsp.exec_cmd' and calls['SUPER + Q'].arg=='kitty')
assert(calls['SUPER + Return'].arg=='kitty')
assert(calls['SUPER + C'].name=='dsp.window.close')
assert(calls['SUPER + R'].arg=='launch-test' and calls['SUPER + SPACE'].arg=='launch-test')
assert(calls['SUPER + M'].arg=='session-test')
assert(calls['SUPER + F1'].arg=='shortcuts-test')
assert(calls['SUPER + Tab'].arg=='windows-test')
for _,entry in ipairs({{'left',-1,0},{'right',1,0},{'up',0,-1},{'down',0,1}}) do
 for _,size in ipairs({{'SUPER + SHIFT + ',40},{'SUPER + CTRL + SHIFT + ',10}}) do
  local key=size[1]..entry[1];local action=calls[key]
  assert(action.name=='dsp.window.resize' and action.arg.relative==true)
  assert(action.arg.x==entry[2]*size[2] and action.arg.y==entry[3]*size[2] and opts[key].repeating==true)
 end
end
for _,key in ipairs({'SUPER + F','SUPER + F11'}) do
 assert(calls[key].name=='dsp.window.fullscreen')
 assert(calls[key].arg.mode=='fullscreen' and calls[key].arg.action=='toggle')
 assert(calls[key].arg.layout_aware==false)
end
assert(opts['SUPER + F11'].dont_inhibit==true and not opts['SUPER + F11'].locked)
assert(calls['SUPER + SHIFT + F'].arg.mode=='maximized')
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
        env={**os.environ,'NOTHING_SHELL_LAUNCHER_COMMAND':'launch-test','NOTHING_SHELL_SESSION_COMMAND':'session-test','NOTHING_SHELL_SHORTCUTS_COMMAND':'shortcuts-test','NOTHING_SHELL_WINDOWS_COMMAND':'windows-test'}
        result=subprocess.run(['lua','-',str(ROOT/'hypr/hyprland.lua')],input=script,text=True,capture_output=True,env=env,timeout=10)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('SHORTCUTS_PASS',result.stdout)
