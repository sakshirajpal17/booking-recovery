# Headout marketplace project

This portfolio case uses simulated booking activity in Paris and Rome. To explore it offline, open these files in order.

1. [Beginner handoff](Guides/Marketplace-Project-Handoff.pdf) explains how a traveler moves from a listing view to a booking and how the analysis was built.
2. [Dashboard preview](marketplace-case/dashboard-preview.pdf) shows all three Metabase tabs. The [funnel image](marketplace-case/booking-funnel.png) shows how much of the original cohort reaches each step.
3. [Decision memo](marketplace-case/decision-memo.pdf) summarizes the findings. The [experiment plan](marketplace-case/experiment.md) describes how to test the calendar change.
4. [Interview and methodology guide](Guides/Marketplace-Interview-and-Methodology.pdf) covers the technical detail and interview discussion.

## Open the interactive dashboard

Extract the whole ZIP on the destination computer. Start Docker with Compose installed and use Python 3.9 or later. In a terminal opened inside the extracted marketplace-case folder, run the following commands in order. The first launch needs internet access to download the Metabase image.

```sh
docker compose up -d
python3 metabase/provision.py
python3 metabase/verify.py
```

Open the new local dashboard address printed by the provisioning script. Use the private dashboard link for editing and the local read-only link for viewing. On a fresh instance the script creates editor credentials in the hidden .local-login.json file on that computer.

On the Supplier priorities tab, hover over a supplier bar to see the affected-traveler count behind its percentage. The PDF is a static preview.

The [technical README](marketplace-case/README.md) covers the simulator, SQL, metric definitions, verification and dataset rebuild. The validated SQLite database and CSV exports are included.
