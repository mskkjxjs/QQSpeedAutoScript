from module.config.stored.classes import (
    StoredBase,
    StoredCounter,
    StoredEsportsLiveProgress,
    StoredExpiredAt0500,
    StoredExpiredAtMonday0500,
    StoredInt,
    StoredRaceProgress,
)


# This file was auto-generated, do not modify it manually. To generate:
# ``` python -m module/config/config_updater.py ```

class StoredGenerated:
    RaceProgress = StoredRaceProgress("Race.RaceStorage.RaceProgress")
    EsportsLiveProgress = StoredEsportsLiveProgress("EsportsLive.EsportsLiveStorage.EsportsLiveProgress")
