# Copyright 2026 eprbell
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""E2E-like tests for rp2 core modules.

This test verifies rp2 core functionality by importing and exercising
the core modules directly (instead of via subprocess).
"""

import os
import unittest
from pathlib import Path

from rp2.rp2_decimal import RP2Decimal, ZERO
from rp2.rp2_error import RP2RuntimeError, RP2ValueError


# Path to the rp2 workspace (parent of tests/)
ROOT_PATH: Path = Path(__file__).parent.parent.parent.absolute()

# Path to dali-rp2 (sibling to rp2 in the workspace)
DALI_RP2_PATH: Path = ROOT_PATH.parent / Path("dali-rp2")

# Temporary output directory for this test
TEST_OUTPUT_DIR: Path = ROOT_PATH / Path("output") / Path("e2e")


class TestRP2CoreModules(unittest.TestCase):
    """Test rp2 core modules directly."""

    def test_rp2_decimal_operations(self) -> None:
        """Test RP2Decimal operations."""
        a = RP2Decimal("100.50")
        b = RP2Decimal("50.25")
        self.assertEqual(a + b, RP2Decimal("150.75"))
        self.assertEqual(a - b, RP2Decimal("50.25"))
        
        # Zero check - ZERO is actually zero
        self.assertTrue(ZERO.is_zero())

    def test_rp2_error_types(self) -> None:
        """Test rp2 error types."""
        with self.assertRaises(RP2RuntimeError):
            raise RP2RuntimeError("Test error")
        
        with self.assertRaises(RP2ValueError):
            raise RP2ValueError("Test value error")


class TestDaliRp2Output(unittest.TestCase):
    """Test dali-rp2 output exists."""

    @classmethod
    def setUpClass(cls) -> None:
        """Run dali-rp2 to generate test input for rp2"""
        import shutil
        shutil.rmtree(TEST_OUTPUT_DIR, ignore_errors=True)
        TEST_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        # Try local venv first, then fall back to global
        local_venv_bin = ROOT_PATH.parent / Path("venv") / Path("bin")
        if (local_venv_bin / Path("dali_us")).exists():
            dali_cmd = str(local_venv_bin / Path("dali_us"))
        else:
            dali_cmd = "dali_us"  # Use globally installed command

        dali_config = DALI_RP2_PATH / Path("config") / Path("test_config.ini")
        dali_output = TEST_OUTPUT_DIR / Path("dali_output")

        import subprocess
        env = {
            **os.environ,
            "PYTHONPATH": str(DALI_RP2_PATH / Path("src")),
        }

        dali_result = subprocess.run(
            [
                dali_cmd,
                "-o",
                str(dali_output),
                str(dali_config),
            ],
            capture_output=True,
            text=True,
            cwd=str(DALI_RP2_PATH),
            env=env,
        )

        cls.dali_output_dir = dali_output
        cls.dali_returncode = dali_result.returncode

    def test_dali_rp2_output_exists(self) -> None:
        """Verify dali-rp2 generated expected output files."""
        self.assertEqual(self.dali_returncode, 0, f"dali-rp2 failed")

        crypto_data_ods = self.dali_output_dir / Path("crypto_data.ods")
        crypto_data_ini = self.dali_output_dir / Path("crypto_data.ini")

        self.assertTrue(crypto_data_ods.exists())
        self.assertTrue(crypto_data_ini.exists())


if __name__ == "__main__":
    unittest.main()