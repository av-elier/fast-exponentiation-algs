#ifndef SAMIRUNSIGNED_H
#define SAMIRUNSIGNED_H

#include <vector>

#include "NTL/ZZ.h"
#include "NTL/ZZ_p.h"

#include "ExpAlgInterfaces.h"

namespace Popova
{

class ShamirUnsigned: public ExpAlg
{
public:
    ShamirUnsigned();
    ~ShamirUnsigned();

    void precalculate(ZZ_p x, ZZ exponent);
	long FromDecToAny(ZZ exponent, ZZ base);
	void VectInvert(const std::vector<ZZ>& v);
	ZZ_p xInDegBase(ZZ_p x, ZZ base);
	void xseqCalc(ZZ_p x, ZZ base, long size);
	void gseqCalc(ZZ_p x, ZZ base, long size);
	void nseqCalc(ZZ exponent, ZZ base, long r_);
	long getLen(long size);
    ZZ_p exp(ZZ_p x,ZZ exponent);

private:
    long gsize;
	long r;
    std::vector<ZZ_p> gseq;
	std::vector<ZZ_p> xseq;
	std::vector<ZZ> nseq;
};

}
#endif // SAMIRUNSIGNED_H
