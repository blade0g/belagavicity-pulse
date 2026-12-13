# Belagavi CityPulse - launch & demo sheet

## Launch (2 minutes after first install)
- Windows: double-click `start.bat`   |   Mac/Linux: `bash start.sh`
- Open http://localhost:3010 (first load ~30 s while Next.js compiles - open every demo page once BEFORE you present).
- Backend API docs: http://localhost:4010/docs

## Optional upgrades (the app works fully without them)
| Want | Do |
|---|---|
| Real Gemma AI answers | put `GOOGLE_API_KEY=...` in `backend/.env` (free at aistudio.google.com), restart backend |
| Mapbox maps | put `NEXT_PUBLIC_MAPBOX_TOKEN=pk...` in `frontend/.env.local`, restart frontend (otherwise OpenStreetMap is used automatically) |
| Command Signal camera YOLO | in `backend`: `.venv\Scripts\python -m pip install ultralytics` (multi-GB), restart backend |

Without a Gemma key the app runs in built-in "offline" mode: formulas decide, a rule-based planner answers the Civic Agent from real tool results.

## 4-minute demo order
1. **Civic Agent** (landing): "Which wards have the worst water situation?" then "What happens in a monsoon flood?"
2. **Water Distribution**: 24x7 vs intermittent, fairness-ranked schedule, tanker dispatch.
3. **City Metabolism**: run *Monsoon Nallah Flood* - watch the resilience score collapse.
4. **Risk Zones**: play the timeline, the 6 reported black spots.
5. **Health Watch**: ward risk linked to water stress + heat.
6. **Command Signal**: junction grid + ambulance corridor (cameras = Caltrans stand-ins).

## Troubleshooting
- Pages empty -> backend window not running, or `frontend/.env.local` lacks `NEXT_PUBLIC_API_URL=http://localhost:4010`.
- Port busy -> close old black windows / restart PC.
- Tests: `cd backend && .venv\Scripts\python -m pytest tests -q`  (50 should pass)
