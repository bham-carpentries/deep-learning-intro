from abc import ABC, abstractmethod

import numpy as np
import pydot
from IPython.display import Image, display


def view_graph(graph: pydot.Dot):
    image = Image(graph.create_png())
    display(image)


class Model(ABC):
    """Abstract base class for a neural network model."""
    def __call__(self, X: np.ndarray) -> np.ndarray:
        """Complete a forward pass of the model given input X (see the `forward` method)."""
        return self.forward(X)

    @abstractmethod
    def to_graph(self, num_inputs: int) -> pydot.Dot:
        """Visualize the model's architecture as a graph."""
        return pydot.Dot(self.__class__.__name__, graph_type="digraph", rankdir="LR")

    @abstractmethod
    def init(self, rng: np.random.Generator, num_inputs: int):
        """Initialize the model's parameters based on the input size.

        Args:
            rng: A random number generator for initializing parameters.
            num_inputs: The number of input features to the model.
        """

    @abstractmethod
    def reset(self):
        """Reset the model's parameters."""

    @abstractmethod
    def forward(self, X: np.ndarray) -> np.ndarray:
        """Compute the output of the model given input X.

        Args:
            X: Input data of shape (..., num_inputs).

        Returns:
            The output of the model after applying the forward pass.
        """
