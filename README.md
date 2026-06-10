Setup Requires Python & Github to be installed

Setup / Run:
1. gh repo clone AllWorkAndNoPlay/MerakiBSSIDs
2. cd MerakiBSSIDs
3. python3 -m venv .venv
4. source .venv/bin/activate
5. pip install meraki
6. export MERAKI_DASHBOARD_API_KEY="your_actual_api_key_here"
7. python3 MerakigetBSSIDs.py

Follow app prompts to choose oringization & Network to Export BSSIDs.
output should be CSV file.
