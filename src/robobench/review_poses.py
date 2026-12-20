"""Forward-only access to the numeric records in the local review NPZ files."""

import math
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from pathlib import Path
from zipfile import ZipExtFile, ZipFile

import numpy as np
from numpy.lib import format


class Rows:
    """Read one pose or light sample at a time, including in compressed NPZs."""

    def __init__(self, stream: ZipExtFile, size: int):
        version = format.read_magic(stream)
        if version == (1, 0):
            shape, fortran, dtype = format.read_array_header_1_0(stream)
        elif version == (2, 0):
            shape, fortran, dtype = format.read_array_header_2_0(stream)
        else:
            raise ValueError(f"Version NPY inconnue {version}")
        if fortran or dtype.kind != "f" or len(shape) < 2 or min(shape) < 1:
            raise ValueError("Échantillons flottants contigus requis")
        start = stream.tell()
        if start + math.prod(shape) * dtype.itemsize != size:
            raise ValueError("Taille de trajectoire incohérente")
        self.shape = shape
        self.stream = stream
        self.offset = start
        self.row = np.empty(shape[1:], dtype=dtype)

    def read(self, index: int) -> np.ndarray:
        """The returned view is valid until the next call."""
        if not 0 <= index < self.shape[0]:
            raise IndexError(index)
        target = self.offset + index * self.row.nbytes
        # A large ZipExtFile.seek can allocate the whole gap between two preview poses.
        remaining = target - self.stream.tell()
        if remaining == -self.row.nbytes:
            return self.row
        if remaining < 0:
            raise ValueError("Lecture des poses dans l’ordre chronologique requise")
        while remaining:
            chunk = self.stream.read(min(remaining, 65536))
            if not chunk:
                raise ValueError("Trajectoire tronquée")
            remaining -= len(chunk)
        if self.stream.readinto(self.row) != self.row.nbytes:
            raise ValueError("Trajectoire tronquée")
        return self.row


@contextmanager
def trajectory(path: Path, labels: list[str]) -> Iterator[tuple[Rows, Rows | None]]:
    # np.load(..., mmap_mode="r") still materializes entire members of a ZIP.
    with ZipFile(path) as archive, ExitStack() as stack:

        def array(name: str) -> Rows:
            info = archive.getinfo(name + ".npy")
            stream = stack.enter_context(archive.open(info))
            assert isinstance(stream, ZipExtFile)
            return Rows(stream, info.file_size)

        poses = array("q")
        if len(poses.shape) != 2 or poses.shape[0] < 2:
            raise ValueError("Trajectoire de poses invalide")
        lights = array("lights") if labels else None
        if lights and lights.shape != (poses.shape[0], len(labels), 3):
            raise ValueError("Voyants et poses désynchronisés")
        yield poses, lights
