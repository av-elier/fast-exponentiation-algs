#include "algorithms/veremeenko.h"

#include <cmath>

namespace Veremeenko {

	/* ============== LeftToRight ============== */

	LeftToRight::LeftToRight()
	{
		setAuthor(L"Veremeenko A. E.");
		setMethod(L"Left-Right");
	}

	ZZ_p LeftToRight::exp(ZZ_p x, ZZ n)
	{
		if (NTL::IsZero(n)) {
			return conv<ZZ_p>(1);
		}

		ZZ_p y = x;
		long bit_length = NTL::NumBits(n);
		for (long i = bit_length - 2; i >= 0; --i) {
			NTL::sqr(y, y);
			if (NTL::bit(n, i)) {
				y *= x;
			}
		}

		return y;
	}


	/* ============== Yao ============== */

	Yao::Yao(long log2_numeral_system_base, long max_exponent_bit_length)
		: _log2_numeral_system_base(log2_numeral_system_base < 1 ? 1 : log2_numeral_system_base),
		  _max_exponent_bit_length(max_exponent_bit_length < 1 ? 1 : max_exponent_bit_length),
		  _numeral_system_base(1L << (log2_numeral_system_base < 1 ? 1 : log2_numeral_system_base))
	{
		setAuthor(L"Veremeenko A. E.");
		setMethod(L"Yao");
	}

	void Yao::precalc(ZZ_p base)
	{
		long count = (_max_exponent_bit_length + _log2_numeral_system_base - 1) / _log2_numeral_system_base;
		_precalculated.assign(count, conv<ZZ_p>(1));
		_precalculated[0] = base;
		ZZ_p cur = base;
		for (long i = 1; i < count; ++i) {
			for (long j = 0; j < _log2_numeral_system_base; ++j) {
				NTL::sqr(cur, cur);
			}
			_precalculated[i] = cur;
		}
	}


	ZZ_p Yao::exp(ZZ n)
	{
		if (NTL::IsZero(n) || _precalculated.empty()) {
			return conv<ZZ_p>(1);
		}

		long bit_length = NTL::NumBits(n);
		long needed = (bit_length + _log2_numeral_system_base - 1) / _log2_numeral_system_base;
		std::vector<ZZ_p> extra;
		if (needed > (long)_precalculated.size()) {
			ZZ_p cur = _precalculated.back();
			extra.reserve(needed - (long)_precalculated.size());
			for (long i = (long)_precalculated.size(); i < needed; ++i) {
				for (long j = 0; j < _log2_numeral_system_base; ++j) {
					NTL::sqr(cur, cur);
				}
				extra.push_back(cur);
			}
		}

		std::vector<long> coefficients(needed, 0);
		// вот так вот не очень красиво получаем коэффициенты разложения
		//cout << "\n\n========== Yao::exp ==========" << endl;
		for (long i = 0, q = 0; i < bit_length; ++q) {
			long power_of_2 = 1;
			for (const long bound = i + _log2_numeral_system_base; i < bound; ++i) {
				//std::cout << i << " ";
				if (NTL::bit(n, i)) {
					coefficients[q] += power_of_2;
				}
				power_of_2 <<= 1;
			}
		}
		//NTL::bit_xor()

		//cout << "n = " << n << endl;
		//for (auto it = coefficients.begin(); it != coefficients.end(); ++it) {
		//	cout << *it << " ";
		//}
		//cout << endl;

		//cout << "x = " << _precalculated[0] << endl;
		//for (auto it = _precalculated.begin(); it != _precalculated.end(); ++it) {
		//	cout << *it << " ";
		//}
		//cout << endl;

		ZZ_p y = conv<ZZ_p>(1);
		ZZ_p u = conv<ZZ_p>(1);
		for (long j = _numeral_system_base - 1; j > 0; --j) {
			for (long i = 0; i < needed; ++i) {
				if (coefficients[i] == j) {
					const ZZ_p& term = (i < (long)_precalculated.size()) ? _precalculated[i] : extra[i - (long)_precalculated.size()];
					u *= term;
				}
			}
			y *= u;
		}

		return y;
	}

}