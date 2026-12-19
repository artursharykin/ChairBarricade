require "TimedActions/ISBaseTimedAction"
require "ChairBarricade/CB_Shared"

-- Wedge a chair from the inventory under a door handle. complete() runs on the server in MP.
-- B42 rebuilds this action server-side from new()'s parameter names: keep o.<param> = <param>.
CB_WedgeChairAction = ISBaseTimedAction:derive("CB_WedgeChairAction")

function CB_WedgeChairAction:isValid()
    if self.started and self.door:IsOpen() then return false end
    return (ChairBarricade.canWedge(self.character, self.door, self.item))
end

function CB_WedgeChairAction:waitToStart()
    self.character:faceThisObject(self.door)
    return self.character:shouldBeTurning()
end

function CB_WedgeChairAction:update()
    self.character:faceThisObject(self.door)
    self.character:setMetabolicTarget(Metabolics.LightWork)
end

function CB_WedgeChairAction:start()
    self:setActionAnim("Loot")
    if self.door:IsOpen() then self.door:ToggleDoor(self.character) end
    self.started = true
end

function CB_WedgeChairAction:stop()
    ISBaseTimedAction.stop(self)
end

function CB_WedgeChairAction:perform()
    ISBaseTimedAction.perform(self)
end

function CB_WedgeChairAction:complete()
    return ChairBarricade.applyWedge(self.character, self.door, self.item)
end

function CB_WedgeChairAction:getDuration()
    if self.character:isTimedActionInstant() then return 1 end
    return 80
end

function CB_WedgeChairAction:new(character, door, item)
    local o = ISBaseTimedAction.new(self, character)
    o.door = door
    o.item = item
    o.maxTime = o:getDuration()
    return o
end
