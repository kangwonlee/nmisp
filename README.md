[![CI](https://github.com/kangwonlee/nmisp/actions/workflows/conda_env_test.yml/badge.svg)](https://github.com/kangwonlee/nmisp/actions/workflows/conda_env_test.yml)

# 사이파이 수치 해석<br>Numerical Methods in SciPy

## 소개<br>Introduction

[![how to use NMISP repo](https://i.ytimg.com/vi/_GN74MRLYcI/hqdefault.jpg)](https://youtu.be/_GN74MRLYcI)

이 저장소는 다양한 수치 해법을 [`Python`](https://ko.wikipedia.org/wiki/%ED%8C%8C%EC%9D%B4%EC%8D%AC) 언어와 그 확장 기능인 `SciPy` 를 이용하여 설명하고자 함.<br>
This repository aims to describe various numerical methods in [`Python`](https://en.wikipedia.org/wiki/Python_%28programming_language%29) programming language and its extension `SciPy`.

## 과정 구성<br>Course Structure

```mermaid
flowchart TD
    A["00 Introduction<br>소개"]
    B["10 Root Finding<br>방정식의 근"]
    C["15 Optimization<br>최적화"]
    D["20 Probability & Statistics<br>확률과 통계"]
    E["28 Interpolation<br>보간법"]
    F["30 Numerical Integration<br>수치 적분"]
    G["35 SymPy<br>기호 연산"]
    H["40 Linear Algebra 1<br>선형대수 1"]
    I["50 ODE<br>상미분방정식"]
    J["60 Linear Algebra 2<br>선형대수 2"]

    A --> B
    A --> D
    A --> H
    B --> C
    B --> E
    E --> F
    F --> G
    F --> I
    H --> J
    H --> I
```

아래 표의 폴더 이름을 클릭하면 그 폴더의 노트북을 Google Colab 에서 바로 여는 링크 모음이 나옴. [`tutorial`](tutorial/link-page.md) 폴더의 링크 모음도 있음.<br>
Click a folder name in the table below for links that open its notebooks directly in Google Colab. There is also a page for the [`tutorial`](tutorial/link-page.md) folder.

| 폴더<br>Folder | 주제<br>Topic | 주요 내용<br>Key Contents |
|:---:|:---:|:---|
| [`00_introduction`](00_introduction/link-page.md) | 소개<br>Introduction | 부동소수점, 파이썬 복습<br>Floating point, Python review |
| [`10_root_finding`](10_root_finding/link-page.md) | 방정식의 근<br>Root Finding | 순차, 이분법, 뉴턴-랩슨<br>Sequential, Bisection, Newton-Raphson |
| [`15_optimization`](15_optimization/link-page.md) | 최적화<br>Optimization | 커브피팅, 분류, 선형계획<br>Curve fitting, Classification, LP |
| [`20_probability`](20_probability/link-page.md) | 확률 통계<br>Probability | 확률변수, 회귀, 판다스<br>Random variables, Regression, Pandas |
| [`28_interpolation`](28_interpolation/link-page.md) | 보간법<br>Interpolation | 보간법<br>Interpolation |
| [`30_num_int`](30_num_int/link-page.md) | 수치 적분<br>Numerical Integration | 직사각형, 사다리꼴, 심프슨, 수렴 차수<br>Rectangle, Trapezoid, Simpson, Convergence order |
| [`35_sympy`](35_sympy/link-page.md) | 기호 연산<br>SymPy | 기호 연산, 보 반력<br>Symbolic math, Beam reaction |
| [`40_linear_algebra_1`](40_linear_algebra_1/link-page.md) | 선형대수 1<br>Linear Algebra 1 | 벡터, 내적, 외적, 행렬<br>Vectors, Dot/Cross product, Matrix |
| [`50_ode`](50_ode/link-page.md) | 상미분방정식<br>ODE | 오일러, 훈, 룽게-쿠타<br>Euler, Heun, Runge-Kutta |
| [`60_linear_algebra_2`](60_linear_algebra_2/link-page.md) | 선형대수 2<br>Linear Algebra 2 | 연립방정식, 고유값, 가우스 소거<br>Systems of equations, Eigenvalues, Gauss elimination |
| [`65_ai_verification`](65_ai_verification/link-page.md) | AI의 주장을 수치적으로 검증<br>AI Numerical Claim Verification | 수치해석적 오라클로 AI 주장 검증<br>Verifying AI claims with a numerical-analysis oracle |

## [Google Colab](https://colab.research.google.com) 에서 실행하기<br>Running on [Google Colab](https://colab.research.google.com)

### 노트북 열기<br>Opening a notebook

1. 이 [저장소](https://github.com/kangwonlee/nmisp)의 `ipynb` 파일을 엶<br>Open an `ipynb` file of [this repository](https://github.com/kangwonlee/nmisp)
1. ![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg) 클릭<br>Click on ![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)
1. `런타임` 아래 `모두 실행` 시도<br>Try `Run all` under `Runtime`

### 변경 사항 저장하기<br>Saving changes to GitHub

1. 저장소의 [분기](https://github.com/kangwonlee/nmisp/fork) 사본을 만듦<br>[Fork](https://github.com/kangwonlee/nmisp/fork) the repository
1. 분기된 저장소에서 `ipynb` 파일을 엶<br>Open the `ipynb` file from the forked repository
1. ![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg) 클릭<br>Click on ![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)
1. 파일을 수정<br>Make changes
1. `파일` 메뉴 아래 `Github 에 사본 저장`<br>Choose `Save a copy in GitHub` under `File` menu

## 로컬 설치<br>Local Installation

### 요구 사항<br>Requirements

* [Git](https://git-scm.com/downloads)
* [Miniconda](https://docs.conda.io/en/latest/miniconda.html) 또는<br>or [Anaconda](https://www.anaconda.com/download)

### 설치 및 실행<br>Setup and Run

``` sh
git clone https://github.com/kangwonlee/nmisp
cd nmisp
conda env create -n nmisp -f ./tests/environment.2026.07.yml
conda activate nmisp
jupyter notebook
```

### 테스트 실행<br>Running Tests

``` sh
conda activate nmisp
pytest -n auto tests/
```

### 설치 동영상<br>Installation video
[![설치 동영상 Installation video](https://i.ytimg.com/vi/NAQn1jQws3Q/hqdefault.jpg)](https://www.youtube.com/embed/videoseries?list=PLA6B0Lmr9oJNVqYMpfpbXxQCZxNrS1Xuo)

## 알림<br>Acknowledgement

* This software was initially supported by the Korea Ministry of Land, Infrastructure, and Transportation. It was also supported by the Korean Agency for Infrastructure Technology Advancement. (18TLRP-B117133-03)
<br>이 소프트웨어는 대한민국 국토교통부 건설교통과학기술진흥원 교통물류연구사업의 지원을 받아 시작되었음. (18TLRP-B117133-03)
* Also, this software got help from generative artificial intelligence : Google Gemini Advance and Anthropic Claude Opus 4.6 in improving the text and source code quality.
<br>또한, 이 소프트웨어는 문장과 코드 품질 향상을 위해 생성형 인공지능 구글 제미니 어드밴스와 앤스로픽 클로드 오퍼스 4.6의 도움을 받았음.

## 추가 참고 자료<br>Further Reading

수치 해석과 과학 계산 교육에 관한 외부 자료.<br>
External resources on numerical methods and scientific-computing pedagogy.

* Wilson, G. *et al.* (2014). [*Best Practices for Scientific Computing*](https://doi.org/10.1371/journal.pbio.1001745). PLOS Biology.
* [scipy-lecture-notes](https://scipy-lectures.org/)
* [jpmorganchase/python-training](https://github.com/jpmorganchase/python-training)
