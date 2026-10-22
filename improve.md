praser
sheduler 
task-openterminal ,create folder,file actions
project memory and project actions
screen_analyzer
capability_registry_v2
base.py
accessibility
use logger
project understanding agent
execution history and stratagy memory
inspect conversation_manager , chat_client
core/diagnostics.py

verification agent

retry 
natural processing

| Phase | What we do | Status |
|---|---|---|
| 1. Inspect execution contracts | Determine how actions are selected and how success/failure is represented | **Do now** |
| 2. Fix execution reporting | Prevent failed or unverified actions from being reported as successful | Next |
| 3. Stabilize planning | Correct capability selection, validate task schemas, reject invalid plans | Next |
| 4. Unify context access | Make relevant world state available to planning and conversation through a shared interface | After the current bugs are understood |
| 5. Improve conversational grounding | Make answers depend on relevant context, capabilities, and execution history | After context integration |
| 6. Improve natural-language understanding | Test paraphrases, compound requests, ambiguous requests, and follow-ups | After the core pipeline is reliable |
| 7. Expand functionality | Add capabilities that Ruby genuinely needs | Ongoing |