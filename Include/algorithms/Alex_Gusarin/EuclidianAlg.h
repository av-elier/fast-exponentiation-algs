#ifndef EUCLIDIANALG_H
#define EUCLIDIANALG_H

#include "NTL/ZZ.h"
#include "NTL/ZZ_p.h"

//namespace Valtonis
namespace
{
    using namespace NTL;

    ZZ findInvr(const ZZ& a,const ZZ& p)//возвращает x уравнения ax = 1 (mod p)
    {
        ZZ normA = a % p;
        if(normA < 0)
            normA += p;
        if(IsZero(normA))
            return conv<ZZ>(0);
        if(normA == 1)
            return conv<ZZ>(1);

        ZZ s[2];//коэффициенты при a
        ZZ t[2];//коэффициенты при p, такие что: r[n-2] = s[0]*a + t[0]*p ; r[n-1] = s[1]*a + t[1]*p
        ZZ r[2];//r[n] = r[0] - r[1]*q[n-1]
        s[0] = 0;
        t[0] = 1;
        r[0] = p;
        s[1] = 1;
        t[1] = 0;
        r[1] = normA;
        ZZ cur_q;
        ZZ cur_r;
        ZZ cur_s;
        while(1)
        {
            if(IsZero(r[1]))
                return conv<ZZ>(0);
            cur_q = r[0] / r[1];
            cur_r = r[0] - r[1] * cur_q;
            cur_s = s[0] - cur_q * s[1];
            if(IsZero(cur_r))
                return conv<ZZ>(0);
            if(cur_r == 1)
            {
                cur_s %= p;
                if(cur_s < 0)
                    cur_s += p;
                return cur_s;
            }
            ZZ cur_t = t[0] - cur_q * t[1];
            t[0] = t[1];
            t[1] = cur_t;
            s[0] = s[1];
            s[1] = cur_s;
            r[0] = r[1];
            r[1] = cur_r;
        }
    }

}//END namespace


#endif // EUCLIDIANALG_H
