require "TimedActions/ISLockDoor"
require "ChairBarricade/CB_Shared"

local CB = ChairBarricade
local vanillaIsValid = ISLockDoor.isValid
function ISLockDoor:isValid()
    if CB.isWedged(self.door) then return false end
    return vanillaIsValid(self)
end
