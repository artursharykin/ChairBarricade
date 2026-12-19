require "TimedActions/ISLockDoor"
require "ChairBarricade/CB_Shared"

-- Vanilla lets a player holding the door's key unlock it even when CustomLock is set.
-- While a chair is wedged under it, nobody unlocks it, key or not.
local CB = ChairBarricade
local vanillaIsValid = ISLockDoor.isValid
function ISLockDoor:isValid()
    if CB.isWedged(self.door) then return false end
    return vanillaIsValid(self)
end
