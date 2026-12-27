#include <vector>

#include "algorithms/Alex_Gusarin/shamirsign.h"
#include "algorithms/Alex_Gusarin/EuclidianAlg.h"

using namespace Valtonis;


ShamirSign::ShamirSign()
{
    size = 0;
    capacity = 0;
    gSize = 0;
    xWithNegativeDeg = NULL;
    NAFs = NULL;
    g = NULL;
}

ShamirSign::~ShamirSign()
{
    delete []NAFs;
    delete []g;
    delete []xWithNegativeDeg;
}

void ShamirSign::setSize(char r)
{
    if(r <= 0)
    {
        size = 0;
        gSize = 0;
        return;
    }
    if(r > capacity)
    {
        delete []NAFs;
        delete []g;
        delete []xWithNegativeDeg;
        NAFs = new NAFRepresentation[r];
        xWithNegativeDeg = new ZZ_p[r];
        long long allocSize = 1;
        for(char i = 0; i < r; ++i)
            allocSize *= 3;
        g = new ZZ_p[allocSize];
        capacity = r;
    }
    size = r;
    gSize = 1;
    for(char i = 0; i < r; ++i)
        gSize *= 3;
}

void ShamirSign::precalculation(const NTL::ZZ_p* const x,const NTL::ZZ* const n,char r)
{
    setSize(r);
    if(size <= 0)
        return;
    std::vector<char> degSequence(r, 0);
    for(char i = 0;i < r;i = i + 1)
    {
        NAFs[i].createNAF(n[i]);
        if(IsZero(x[i]))
            xWithNegativeDeg[i] = 1;
        else
            xWithNegativeDeg[i] = inv(x[i]);
        degSequence[i] = 0;
    }
    g[0] = 1;
    degSequence[0] = 1;
    for(long long i = 1;i < gSize;i = i + 1)
    {
        g[i] = 1;
        for(char k = 0;k < r;k = k + 1)
        {
            switch(degSequence[k])
            {
                case 0:
                    break;
                case 1:
                    g[i] *= x[k];
                    break;
                case -1:
                    g[i] *= xWithNegativeDeg[k];
            }
        }
        next(&degSequence[0],r);
    }
}

ZZ_p ShamirSign::exp(const NTL::ZZ_p* const x,const NTL::ZZ* const n,char r)
{
    if(r <= 0)
        return conv<ZZ_p>(1);
    for(char i = 0; i < r; ++i)
    {
        if(IsZero(x[i]) && !IsZero(n[i]))
            return conv<ZZ_p>(0);
    }
    precalculation(x,n,r);
    unsigned long long maxLen = getMaxNAFLength();
    std::vector<char> degSequence(size, 0);
    ZZ_p y = conv<ZZ_p>(1);
    for(long long i = (long long)maxLen - 1;i >= 0;i = i - 1)
    {
        sqr(y,y);
        for(char k = 0;k < size;k = k + 1)
        {
            degSequence[k] = NAFs[k].getBitVal(i);
        }
        y *= getg(&degSequence[0]);
    }
    return y;
}

const ZZ_p& ShamirSign::getg(char* seq)
{
    long long pos = 0;
    long long degOf3 = 1;
    for(char i = 0;i < size;i = i + 1)
    {
        switch(seq[i])
        {
            case 0:
                break;
            case 1:
                pos = pos + degOf3;
                break;
            case -1:
                pos = pos + 2 * degOf3;
        }
        degOf3 = degOf3 * 3;
    }
    return g[pos];
}

void ShamirSign::next(char* seq,char sz)
{
    bool fin;
    for(char i = 0;i < sz;i = i + 1)
    {
        fin = true;
        switch(seq[i])
        {
            case 0:
                seq[i] = 1;
                break;
            case 1:
                seq[i] = -1;
                break;
            case -1:
                seq[i] = 0;
                fin = false;
        }
        if(fin == true)
        {
            break;
        }
    }
}

unsigned long long ShamirSign::getMaxNAFLength()
{
    unsigned long long maxLen = 0;
    unsigned long long curLen;
    for(char i = 0;i < size;i = i + 1)
    {
        curLen = NAFs[i].getSize();
        if(curLen > maxLen)
        {
            maxLen = curLen;
        }
    }
    return maxLen;
}
