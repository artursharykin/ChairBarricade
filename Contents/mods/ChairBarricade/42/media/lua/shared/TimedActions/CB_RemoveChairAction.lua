require "TimedActions/ISBaseTimedAction"
require "ChairBarricade/CB_Shared"

-- Pull a wedged chair back out: chair returns to inventory, door gets its lock state and health back.
CB_RemoveChairAction = ISBaseTimedAction:derive("CB_RemoveChairAction")

function CB_RemoveChairAction:isValid()
    return (ChairBarricade.canRemove(self.character, self.chair))
end

function CB_RemoveChairAction:waitToStart()
    self.character:faceThisObject(self.chair)
    return self.character:shouldBeTurning()
end

function CB_RemoveChairAction:update()
    self.character:faceThisObject(self.chair)
    self.character:setMetabolicTarget(Metabolics.LightWork)
end

function CB_RemoveChairAction:start()
    self:setActionAnim("Loot")
end

function CB_RemoveChairAction:stop()
    ISBaseTimedAction.stop(self)
end

function CB_RemoveChairAction:perform()
    ISBaseTimedAction.perform(self)
end

function CB_RemoveChairAction:complete()
    return ChairBarricade.applyRemove(self.character, self.chair)
end

function CB_RemoveChairAction:getDuration()
    if self.character:isTimedActionInstant() then return 1 end
    return 60
end

function CB_RemoveChairAction:new(character, chair)
    local o = ISBaseTimedAction.new(self, character)
    o.chair = chair
    o.maxTime = o:getDuration()
    return o
end
