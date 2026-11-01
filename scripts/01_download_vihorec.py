"""Tải ViHoRec (commit cố định trong config) về data/raw/vihorec."""

from backend.core.config import load_config
from backend.core.logging import get_logger
from backend.data import vihorec

cfg = load_config()
log = get_logger("01_download_vihorec", cfg["paths"]["logs"] / "01_download_vihorec.log")
for path in vihorec.download(cfg["paths"]["vihorec"], cfg["vihorec"]["repo"], cfg["vihorec"]["ref"]):
    log.info("Đã tải %s", path)

data = vihorec.load(cfg["paths"]["vihorec"])
log.info("%d user × %d khách sạn | train %d / val %d / test %d",
         data.n_users, data.n_items, len(data.train), len(data.val), len(data.test))
