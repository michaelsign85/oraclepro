"""Portable inference for the pinned Forex CNN-GRU. No training runtime required."""
import numpy as np


def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-50,50)))


def encode(x,w):
    def layer(name,count):
        return [w[f'{name}/vars/{i}'] for i in range(count)]

    def norm(x,suffix):
        gamma,beta,mu,var=layer('batch_normalization'+suffix,4)
        return (x-mu)*(gamma/np.sqrt(var+.001))+beta

    for suffix in ('','_1'):
        kernel,bias=layer('conv1d'+suffix,2)
        pad=np.pad(x,((0,0),(1,1),(0,0)))
        x=sum(pad[:,i:i+x.shape[1]]@kernel[i] for i in range(3))+bias
        x=norm(np.maximum(x,0),suffix)
    x=np.maximum(x[:,::2],x[:,1::2])
    for i,suffix in enumerate(('','_1')):
        kernel,recurrent,bias=layer('gru'+suffix+'/cell',3)
        proj=x@kernel+bias[0]
        state=np.zeros((len(x),len(recurrent)),np.float32)
        steps=[]
        for obs in proj.transpose(1,0,2):
            a,b,c=np.split(obs,3,axis=1)
            u,v,h=np.split(state@recurrent+bias[1],3,axis=1)
            z=sigmoid(a+u)
            state=z*state+(1-z)*np.tanh(c+sigmoid(b+v)*h)
            steps.append(state)
        x=norm(np.stack(steps,axis=1) if not i else state,'_'+str(i+2))
    k,b=layer('dense',2)
    x=np.maximum(x@k+b,0)
    k,b=layer('dense_1',2)
    return x,sigmoid(x@k+b).ravel()
