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

"""
End-to-end test for dali-rp2 output being processed by rp2.

This test verifies that the ODS output from dali-rp2 can be successfully
processed by rp2 to generate tax reports.
"""

import os
import shutil
import subprocess
import unittest
from pathlib import Path


# Path to the rp2 workspace (parent of tests/)
ROOT_PATH: Path = Path(__file__).parent.parent.parent.absolute()

# Path to dali-rp2 (sibling to rp2 in the workspace)
DALI_RP2_PATH: Path = ROOT_PATH.parent / Path("dali-rp2")

# Temporary output directory for this test
TEST_OUTPUT_DIR: Path = ROOT_PATH / Path("output") / Path("e2e")


class TestDaliRp2E2E(unittest.TestCase):
    """End-to-end test for dali-rp2 output → rp2 processing"""

    @classmethod
    def setUpClass(cls) -> None:
        """Run dali-rp2 to generate test input for rp2"""
        # Clean up output directory
        shutil.rmtree(TEST_OUTPUT_DIR, ignore_errors=True)
        TEST_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        # Get the dali_us command - try local venv first, then fall back to global
        local_venv_bin = ROOT_PATH.parent / Path("venv") / Path("bin")
        if (local_venv_bin / Path("dali_us")).exists():
            dali_cmd = str(local_venv_bin / Path("dali_us"))
        else:
            dali_cmd = "dali_us"  # Use globally installed command

        # Run dali-rp2 to generate ODS output using the dali_us entry point
        dali_config = DALI_RP2_PATH / Path("config") / Path("test_config.ini")
        dali_output = TEST_OUTPUT_DIR / Path("dali_output")

        env = {
            **os.environ,
            "PYTHONPATH": str(DALI_RP2_PATH / Path("src")),
            "COVERAGE_FILE": str(ROOT_PATH / ".coverage_dali"),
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

        # Store dali output for tests
        cls.dali_output_dir = dali_output
        cls.dali_stdout = dali_result.stdout
        cls.dali_stderr = dali_result.stderr
        cls.dali_returncode = dali_result.returncode

    def test_dali_rp2_e2e(self) -> None:
        """End-to-end test: dali-rp2 generates output → rp2 processes it → reports created"""
        
        # Step 1: Verify dali-rp2 ran successfully
        self.assertEqual(
            self.dali_returncode,
            0,
            f"dali-rp2 failed with code {self.dali_returncode}\nstderr: {self.dali_stderr}",
        )

        # Verify output files exist
        crypto_data_ods = self.dali_output_dir / Path("crypto_data.ods")
        crypto_data_ini = self.dali_output_dir / Path("crypto_data.ini")

        self.assertTrue(crypto_data_ods.exists(), "dali-rp2 did not generate crypto_data.ods")
        self.assertTrue(crypto_data_ini.exists(), "dali-rp2 did not generate crypto_data.ini")

        # Step 2: Run rp2 on the dali-rp2 output
        # Try local venv first, then fall back to global
        local_venv_bin = ROOT_PATH.parent / Path("venv") / Path("bin")
        if (local_venv_bin / Path("rp2_us")).exists():
            rp2_cmd = str(local_venv_bin / Path("rp2_us"))
        else:
            rp2_cmd = "rp2_us"  # Use globally installed command

        rp2_output = TEST_OUTPUT_DIR / Path("rp2_output")

        env = {
            **os.environ,
            "PYTHONPATH": str(ROOT_PATH / Path("src")),
        }

        rp2_result = subprocess.run(
            [
                rp2_cmd,
                "-o",
                str(rp2_output),
                str(self.dali_output_dir / Path("crypto_data.ini")),
                str(self.dali_output_dir / Path("crypto_data.ods")),
            ],
            capture_output=True,
            text=True,
            cwd=str(ROOT_PATH),
            env=env,
        )

        # Step 3: Verify rp2 ran successfully
        self.assertEqual(
            rp2_result.returncode,
            0,
            f"rp2 failed with code {rp2_result.returncode}\nstderr: {rp2_result.stderr}",
        )

        # Step 4: Verify expected output files exist
        expected_files = [
            "fifo_open_positions.ods",
            "fifo_rp2_full_report.ods",
            "fifo_tax_report_us.ods",
        ]

        for filename in expected_files:
            filepath = rp2_output / Path(filename)
            self.assertTrue(
                filepath.exists(),
                f"rp2 did not generate expected output file: {filename}",
            )


if __name__ == "__main__":
    unittest.main()