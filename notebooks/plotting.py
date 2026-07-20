import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import ConnectionPatch
from matplotlib.colors import Normalize


def plot_line(x, y):
    """Plot a line graph of y vs x."""
    _, ax = plt.subplots()
    ax.plot(x, y)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.grid()
    return ax


def plot_contour(X, Y, z, ax=None, show_ticks=False,
                 xlabel="", ylabel="", zlabel="") -> tuple[matplotlib.axes.Axes, matplotlib.colorbar.Colorbar]:
    """Plot a contour plot of z over the grid defined by X and Y.

    Args:
        X: 2D array of x-coordinates
        Y: 2D array of y-coordinates
        z: 1D array of values to contour, must be the same size as X and Y
        ax: optional matplotlib axes to plot on
        show_ticks: whether to show ticks on the axes
        xlabel: label for the x-axis
        ylabel: label for the y-axis
        zlabel: label for the colorbar

    Returns:
        Tuple of the matplotlib axes colorbar objects.
    """
    if X.shape != Y.shape:
        raise ValueError("X and Y must have the same shape")
    Z = z.reshape(X.shape)
    if ax is None:
        fig, ax = plt.subplots()
    else:
        fig = ax.figure
    mappable = ax.contourf(X, Y, Z, levels=10)
    cax = ax.inset_axes([1.05, 0, 0.05, 1])  # [x, y, width, height] in axes coords
    cbar = fig.colorbar(mappable, cax=cax)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    cbar.set_label(zlabel)
    ax.set_box_aspect(1)
    if not show_ticks:
        ax.tick_params(left=False, labelleft=False, bottom=False, labelbottom=False)
        cax.tick_params(right=False, labelright=False)
    return ax, cbar


def create_grid(rows_per_col: list[int], cell_size: float = 3.0,
                hspace: float = 0.1, wspace: float = 0.1) -> tuple[matplotlib.figure.Figure, list[list[matplotlib.axes.Axes]]]:
    """Create a grid of subplots with a specified number of rows in each column.

    Args:
        rows_per_col: number of rows in each column, e.g. [1, 2, 3]
        cell_size: side length in inches of the smallest (square) axes
        hspace: height spacing between subplots
        wspace: width spacing between subplots
    Returns:
        Tuple of the matplotlib figure and list of axes objects.
    """
    num_cols = len(rows_per_col)
    max_rows = max(rows_per_col)
    grid_rows = np.lcm.reduce(rows_per_col)   # ensures every column divides evenly

    fig = plt.figure(figsize=(cell_size * num_cols, cell_size * max_rows), layout="constrained")
    gs = fig.add_gridspec(grid_rows, num_cols, hspace=hspace, wspace=wspace)

    axes = []
    for col, nrows in enumerate(rows_per_col):
        span = grid_rows // nrows    # how many grid rows each axes spans
        col_axes = []
        for row in range(nrows):
            ax = fig.add_subplot(gs[row * span : (row + 1) * span, col])
            col_axes.append(ax)
        axes.append(col_axes)

    return fig, axes


def connect_axes_by_weights(axA: matplotlib.axes.Axes, axesB: list[matplotlib.axes.Axes],
                            weights: np.ndarray, cmap: str ="RdBu_r",
                            vmin: float=-1.0, vmax: float=1.0, clip: bool = False) -> list[ConnectionPatch]:
    """Connect current axes `axA` to a list of axes `axesB` with arrows colored by `weights`.

    Args:
        axA: the source axes to connect from
        axesB: list of target axes to connect to
        weights: 1D array of weights to color the arrows, must be the same length as `axesB`
        cmap: colormap to use for coloring the arrows
        vmin: minimum value for normalization of weights
        vmax: maximum value for normalization of weights
        clip: whether to clip the weights to the range [vmin, vmax]

    Returns:
        List of ConnectionPatch objects representing the arrows connecting the axes.
    """
    fig = axA.figure
    cmap = plt.get_cmap(cmap)
    norm = Normalize(vmin=vmin, vmax=vmax, clip=clip)

    if any(fig is not axB.figure for axB in axesB):
        raise ValueError("Both axes must belong to the same figure")

    if weights.ndim != 1:
        raise ValueError("Weights must be a 1D array")

    if weights.shape[0] != len(axesB):
        raise ValueError("Weights must be the same size as the number of axes")

    connections = []
    for k, axB in enumerate(axesB):
        weight = weights[k]
        con = ConnectionPatch(
            xyA=(1, 0.5), coordsA="axes fraction", axesA=axA,
            xyB=(0, 0.5), coordsB="axes fraction", axesB=axB,
            linewidth=1.0, arrowstyle="-",
            color=cmap(norm(weight))
        )
        fig.add_artist(con)
        connections.append(con)
    return connections
