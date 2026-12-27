from copy import deepcopy
import pytest
from t3.research.dataset import load
from t3.research.experiments.scoring import (
    normalize, score, solve, classify, masked, WEIGHTS, ABLATIONS)
from t3.research.experiments.study import parity


@pytest.mark.parametrize("weights", [(0,)*4,(-1,1,2,1),(1,2,3,float("inf")),
                                     (float("nan"),1,2,1),(1,)])
def test_invalid(weights):
    with pytest.raises(ValueError):
        normalize(weights)


def test_grids():
    assert len(WEIGHTS)==8 and len(ABLATIONS)==9
    assert all(sum(w)==pytest.approx(1) for w in WEIGHTS+ABLATIONS)
    assert ABLATIONS[2]==pytest.approx((4/7,0,2/7,1/7))
    assert ABLATIONS[8]==ABLATIONS[4]


def test_optional_evidence():
    _,_,a,_,fs,_ = load()[0][0]
    i = a.interfaces[0]
    f = next(x for x in fs if x.name==i.name)
    i.protocol = "JTAG"
    assert score(i,f,WEIGHTS[1],"M1")==(.75,4)
    i.data_type = None
    i.fields = []
    assert score(i,f,strategy="M1")==(.5714,2)
    assert score(i,f)==(.4,2)
    i.protocol = "UNKNOWN"
    assert score(i,f,strategy="M2")== (1.,1)
    assert classify(1,1,.75,"M2")=="review"
    i.name = "---"
    assert score(i,f,strategy="M1")== (0.,0)
    assert solve([i],[f],strategy="M1",eligibility=0)[0]["function"] is None


def test_boundary_reassignment():
    _,_,a,_,fs,_ = load()[0][0]
    i = a.interfaces[0]
    f = next(x for x in fs if x.name==i.name)
    i.protocol,i.data_type = "UNKNOWN",None
    duplicate = i.model_copy(update={"id":"Z"})
    r = solve([i,duplicate],[f],auto=.5)
    assert [x["status"] for x in r]==["matched","unmatched"]
    assert r==solve([duplicate,i],[f],auto=.5)
    assert solve([i],[f],eligibility=.51)[0]["score"] is None
    for lo,hi in [(-1,.7),(.5,1.1),(.6,.5),(float("nan"),1)]:
        with pytest.raises(ValueError):
            solve([i],[f],eligibility=lo,auto=hi)


def test_masks_and_production():
    pool,_ = load()
    before = deepcopy(pool)
    parity(pool)
    small = pool[:4]
    x,mask,n = masked(small,7300,.25)
    assert len(mask)==15 and n==60
    assert x!=small and masked(small,7300,.25)[1]==mask
    assert masked(small,7300,.5)[1][:15]==mask
    assert pool==before
