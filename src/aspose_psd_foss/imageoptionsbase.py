from abc import ABC, abstractmethod

# Provides the base type for image export options.

class ImageOptionsBase(ABC):
    """Provides the base type for image export options."""
    def __enter__(self):
        """Enter the context manager."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit the context manager and dispose."""
        self.dispose()
        return False

    @abstractmethod
    def dispose(self):
        """Releases the options. The current options hold no resources."""
        pass
