# 무작위 수 모듈
# Random number module
import numpy.random as nr
import matplotlib.pyplot as plt
import numpy as np


# Initialize random number generator
# 난수 발생기 초기화
nr.seed()


def plot(f, x_start:float, x_end:float, x_interval:float=None, epsilon:float=0.15, f_label:str='$y=x^2-10$') -> np.ndarray:
    if x_interval is None:
        x_interval = x_end - x_start

    x = np.arange(x_start, x_end+0.1*x_interval, x_interval)
    # y = x^2
    plt.plot(x, f(x), 'ko', label=f_label)
    # y = 0
    plt.plot(x, np.zeros_like(x), 'ro', label='$y=0$')

    # +/- epsilon
    plt.plot(x, epsilon * np.ones_like(x), 'r-.', label=r'$+\epsilon$')
    plt.plot(x, -epsilon * np.ones_like(x), 'r--', label=r'$-\epsilon$')

    # x 축 이름표
    # x axis label
    plt.xlabel('x')

    # y 축 이름표
    # y axis label
    plt.ylabel('y')

    # 범례 표시
    # Show legend
    plt.legend()

    # 모눈 표시
    # Indicate grid
    plt.grid()

    return x


def plot_derivative(df_dx, x_array):
    # y = 2x
    plt.plot(x_array, df_dx(x_array), 'b.', label=r'$\frac{df}{dx}$')

    # 범례 표시
    # Show legend
    plt.legend()


def plot_one_tangent(f, df_dx, x_i, x_interval):
    y_i = f(x_i)
    slope = df_dx(x_i)

    x_tangent_array = np.linspace(x_i - x_interval * 2, x_i + x_interval * 2, 4+1)
    y_tangent_array = slope * (x_tangent_array - x_i) + y_i

    plt.plot(x_tangent_array, y_tangent_array, color=nr.random(3), alpha=0.5)


def plot_many_tangents(f, df_dx, x_array):

    x_interval = x_array[1] - x_array[0]

    for x_i in x_array:

        plot_one_tangent(f, df_dx, x_i, x_interval)
