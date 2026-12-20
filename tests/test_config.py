"""Test cho src/config.py: đọc YAML, kiểm tra đủ mục bắt buộc, trả về cấu hình không sửa được."""

from pathlib import Path

import pytest

from src.config import ConfigError, load_config

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", ["fake.yaml", "default.yaml"])
def test_loads_repo_configs_with_required_sections(name: str) -> None:
    cfg = load_config(ROOT / "configs" / name)

    assert cfg["split"]["group_key"] == "thread_id"
    assert cfg["retrieval"]["top_k"] == 20
    assert cfg["encoder"]["name"]


def test_missing_section_raises_clear_error(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("seed: 1\ndata: {adapter: fake, root: x, out_dir: y}\n", encoding="utf-8")

    with pytest.raises(ConfigError, match="split"):
        load_config(bad)


def test_missing_file_raises_clear_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="không tìm thấy"):
        load_config(tmp_path / "nope.yaml")


def test_config_is_read_only() -> None:
    cfg = load_config(ROOT / "configs" / "fake.yaml")

    with pytest.raises(TypeError):
        cfg["seed"] = 0  # type: ignore[index]
    with pytest.raises(TypeError):
        cfg["data"]["root"] = "khac"  # type: ignore[index]
