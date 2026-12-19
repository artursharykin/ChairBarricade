# Mocked-engine test of CB_Shared.lua (run: pip install lupa; python3 tools/logic_test.py). Not a substitute for in-game testing.
import os
from lupa import LuaRuntime
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../Contents/mods/ChairBarricade/42/media/lua/')
L = LuaRuntime()
L.execute('''
function require() end
function instanceof(o, c) return o.cls == c end
SandboxVars = { ChairBarricade = { DoorHealthMultiplier = 5 } }
squares = {}
function sqkey(x,y,z) return x..","..y..","..z end
function mksq(x,y,z) local s = { x=x,y=y,z=z, objs={}, movers={}, solid=false }
  function s:getX() return self.x end function s:getY() return self.y end function s:getZ() return self.z end
  function s:getObjects() local o = self.objs; return { size=function() return #o end, get=function(_, i) return o[i+1] end } end
  function s:getMovingObjects() local o = self.movers; return { size=function() return #o end, get=function(_, i) return o[i+1] end } end
  function s:isSolid() return self.solid end function s:isSolidTrans() return false end function s:isFree() return not self.solid end
  function s:AddTileObject(o) table.insert(self.objs, o); o.sq = self; o.idx = #self.objs end
  function s:RemoveTileObject(o) EVENT(o); for i,v in ipairs(self.objs) do if v == o then table.remove(self.objs, i) end end; o.idx = -1 end
  function s:canReachTo() return true end
  squares[sqkey(x,y,z)] = s; return s end
function getCell() return { getGridSquare = function(_, x,y,z) return squares[sqkey(x,y,z)] end } end
for x=8,12 do for y=8,12 do mksq(x,y,0) end end
function mkobj(t)
  function t:hasModData() return self.md ~= nil end function t:getModData() self.md = self.md or {}; return self.md end
  function t:getName() return self.name end function t:getObjectIndex() return self.idx or 0 end function t:getSquare() return self.sq end
  function t:getProperties() return { has = function(_, k) return self.props and self.props[k] end } end
  function t:transmitModData() end function t:transmitCompleteItemToClients() end return t end
door = mkobj({ cls="IsoDoor", north=true, hp=500, lockedKey=false, open=false })
function door:getNorth() return self.north end function door:getHealth() return self.hp end function door:setHealth(h) self.hp = h end
function door:getMaxHealth() return 500 end function door:isLockedByKey() return self.lockedKey end function door:setLockedByKey(v) self.lockedKey = v end
function door:syncIsoObject() end function door:IsOpen() return self.open end
squares[sqkey(10,10,0)]:AddTileObject(door)
IsoDoor = { getGarageDoorIndex = function() return -1 end }
buildUtil = { getDoubleDoorObjects = function() return {} end }
AdjacentFreeTileFinder = { privTrySquareForWalls = function() return true end }
IsoObject = { new = function(sq, spr, name) return mkobj({ cls="IsoObject", spr=spr, name=name }) end }
function isServer() return false end function isClient() return false end
inv = { items = {} }
function inv:Remove(i) for k,v in ipairs(self.items) do if v == i then table.remove(self.items, k) end end; i.cont = nil end
function inv:AddItem(i) table.insert(self.items, i); i.cont = self end
function inv:getItems() local o = self.items; return { size=function() return #o end, get=function(_, i) return o[i+1] end } end
function sendRemoveItemFromContainer() end function sendAddItemToContainer() end
function mkitem(spr) local it = { cls="Moveable", spr=spr, cond=7 }
  function it:getWorldSprite() return self.spr end function it:getContainer() return self.cont end
  function it:getCondition() return self.cond end function it:setCondition(c) self.cond = c end return it end
function instanceItem(t) return mkitem((t:gsub("^Moveables%.", ""))) end
player = { x=10.5, y=10.6, equipped=nil }
function player:getX() return self.x end function player:getY() return self.y end function player:getInventory() return inv end
function player:getCurrentSquare() return squares[sqkey(math.floor(self.x), math.floor(self.y), 0)] end
function player:isEquipped(i) return self.equipped == i end function player:removeFromHands(i) self.equipped = nil end
''')
for f in ('shared/ChairBarricade/CB_ChairData.lua', 'shared/ChairBarricade/CB_Shared.lua'): L.execute(open(root + f).read())
L.execute('''
CB = ChairBarricade
EVENT = function(o) if o:getName() == CB.OBJ_NAME then local c = CB.data(o); if c and CB.releaseDoor(c) then print("  [hook] door released") end end end
local function line(...) print(...) end
local chair = mkitem("furniture_seating_indoor_02_6"); inv:AddItem(chair); player.equipped = chair
line("1 reading doors creates no modData:", (CB.doorState(door) == nil) and not door:hasModData())
line("2 wedge:", CB.applyWedge(player, door, chair), "| hands cleared:", player.equipped == nil, "| inv:", #inv.items)
line("3 door hp/locked/CustomLock/isWedged:", door.hp, door.lockedKey, door:getModData().CustomLock, CB.isWedged(door))
local w = CB.wedgeOn(squares[sqkey(10,10,0)]); line("4 wedge sprite:", w.spr)
line("5 second wedge refused:", CB.canWedge(player, door, mkitem("furniture_seating_indoor_02_6")))
line("6 remove:", CB.applyRemove(player, w), "| got back:", inv.items[1] and inv.items[1].spr, "cond", inv.items[1] and inv.items[1].cond)
line("7 door after remove hp/locked/CustomLock/state:", door.hp, door.lockedKey, door:getModData().CustomLock, CB.doorState(door))
inv.items = {}
local c2 = mkitem("furniture_seating_indoor_02_56"); inv:AddItem(c2); CB.applyWedge(player, door, c2)
local w2 = CB.wedgeOn(squares[sqkey(10,10,0)]); squares[sqkey(10,10,0)]:RemoveTileObject(w2)
line("8 after sledgehammer hp/locked/CustomLock/state/isWedged:", door.hp, door.lockedKey, door:getModData().CustomLock, CB.doorState(door), CB.isWedged(door))
door.props = { GarageDoor = true }; local c3 = mkitem("furniture_seating_indoor_02_6"); inv:AddItem(c3)
line("9 garage door refused:", CB.canWedge(player, door, c3)); door.props = nil
local ss = CB.standSquares(squares[sqkey(10,10,0)], "N"); local t = {} for _, s in ipairs(ss) do t[#t+1] = s:getX()..","..s:getY() end
line("10 stand squares (chair 10,10, door on its N edge):", table.concat(t, " "))
player.y = 9.4; local x, y, z, e = CB.placement(door, player); line("11 from the north side the chair goes to:", x, y, e)
door.lockedKey = true; inv.items = {}; local c4 = mkitem("furniture_seating_indoor_02_6"); inv:AddItem(c4); player.y = 10.6
CB.applyWedge(player, door, c4); local w4 = CB.wedgeOn(squares[sqkey(10,10,0)]); CB.applyRemove(player, w4)
line("12 door that was locked before stays locked after removal:", door.lockedKey)
''')
