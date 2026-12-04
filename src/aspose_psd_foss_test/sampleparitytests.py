import pathlib
import pytest

from aspose_psd_foss_test.psdtestfixturebase import PsdTestFixtureBase


class TestSampleParity(PsdTestFixtureBase):
    """Verifies that paired FOSS and PyPI samples use identical application source."""

    @pytest.mark.parametrize(
        "sample_name",
        [
            "Basic",
            "Layers",
            "StructuralEditing",
            "Streams",
        ],
    )
    def test_program_files_match_byte_for_byte(self, sample_name: str):
        """
        Checks that a sample pair has byte-for-byte identical entry point source.

        :param sample_name: The shared sample scenario name.
        """
        samples_directory = self.find_samples_directory()
        foss_path = pathlib.Path(
            samples_directory,
            f"aspose_psd_foss_samples_{sample_name.lower()}",
            "program.py",
        )
        pypi_path = pathlib.Path(
            samples_directory,
            f"aspose_psd_pypi_samples_{sample_name.lower()}",
            "program.py",
        )

        assert foss_path.is_file(), f"Missing FOSS sample: {foss_path}"
        assert pypi_path.is_file(), f"Missing PyPI sample: {pypi_path}"
        assert (
            pypi_path.read_bytes() == foss_path.read_bytes()
        ), f"The {sample_name} sample programs must be identical."

    def find_samples_directory(self) -> str:
        """
        Locates the samples directory from the current working directory.
        
        :return: The absolute path to the samples directory.
        """
        current_dir = pathlib.Path.cwd()
        
        while current_dir != current_dir.parent:
            samples_dir = current_dir / "samples"
            if (samples_dir / "aspose_psd_foss_samples_basic").is_dir():
                return str(samples_dir)
            current_dir = current_dir.parent
        
        raise DirectoryNotFoundException(
            "Could not locate the repository samples directory from the current working directory."
        )


class DirectoryNotFoundException(Exception):
    """Exception raised when a required directory is not found."""
    pass
