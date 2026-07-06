conda create --prefix ./env python=3.10
conda activate ./env

conda env export > environment.yml

conda env create -f environment.yml

conda install paddlepaddle==2.6.1 --channel https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/Paddle/
