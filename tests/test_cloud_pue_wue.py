import tempfile
import unittest
from unittest import mock

from codecarbon.emissions_tracker import OfflineEmissionsTracker
from codecarbon.input import DataSource
from tests.testutils import get_custom_mock_open

empty_conf = "[codecarbon]"


def published(provider, region):
    df = DataSource().get_cloud_pue_wue_data()
    row = df.loc[(df["provider"] == provider) & (df["region"] == region)].iloc[0]
    return row["pue"], row["wue"]


class TestCloudPueWue(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        patcher = mock.patch(
            "builtins.open", new_callable=get_custom_mock_open(empty_conf, empty_conf)
        )
        self.addCleanup(patcher.stop)
        patcher.start()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def make_tracker(self, **kwargs):
        return OfflineEmissionsTracker(output_dir=self.temp_dir.name, **kwargs)

    def test_region_values_used_when_not_set(self):
        tracker = self.make_tracker(cloud_provider="aws", cloud_region="us-east-1")
        tracker._apply_cloud_pue_wue()
        pue, wue = published("aws", "us-east-1")
        self.assertEqual(tracker._pue, pue)
        self.assertEqual(tracker._wue, wue)
        self.assertEqual(tracker._conf["wue"], wue)

    def test_user_values_take_precedence(self):
        tracker = self.make_tracker(
            cloud_provider="aws", cloud_region="us-east-1", pue=1.5
        )
        tracker._apply_cloud_pue_wue()
        _, wue = published("aws", "us-east-1")
        self.assertEqual(tracker._pue, 1.5)
        self.assertEqual(tracker._wue, wue)

    def test_missing_value_keeps_default(self):
        tracker = self.make_tracker(cloud_provider="aws", cloud_region="af-south-1")
        tracker._apply_cloud_pue_wue()
        pue, _ = published("aws", "af-south-1")
        self.assertEqual(tracker._pue, pue)
        self.assertEqual(tracker._wue, 0)

    def test_unknown_region_keeps_defaults(self):
        tracker = self.make_tracker(cloud_provider="aws", cloud_region="xx-nowhere-1")
        tracker._apply_cloud_pue_wue()
        self.assertEqual(tracker._pue, 1.0)
        self.assertEqual(tracker._wue, 0)

    def test_private_infra_keeps_defaults(self):
        tracker = self.make_tracker(country_iso_code="USA")
        tracker._apply_cloud_pue_wue()
        self.assertEqual(tracker._pue, 1.0)
        self.assertEqual(tracker._wue, 0)
