/*
 * MyTests.h
 *
 *  Created on: 28 окт. 2013 г.
 *      Author: Adelier
 */

#ifndef _EXP_ALG_TESTS_H_
#define _EXP_ALG_TESTS_H_

#include <exception>
#include <iostream>
#include <vector>

#include "NTL/ZZ.h"
#include "NTL/ZZ_p.h"

#include "ExpAlgInterfaces.h"
#include "algorithms/adelier/RightToLeftByAdelier.h"
#include "algorithms/Popova/ShamirUnsigned.h"
#include "algorithms/Alex_Gusarin/shamirsign.h"
#include "algorithms/dvork1ng/MultiExpUnsigned.h"
#include "algorithms/dvork1ng/MultiExpSigned.h"

NTL_CLIENT;

namespace ExpAlgTests {

struct TestValues
{
	ZZ prime;
	ZZ base;
	ZZ exponent;
	ZZ result;
	TestValues(ZZ p, ZZ b, ZZ e, ZZ r) : prime(p), base(b),
		exponent(e), result(r) {}
};

static const ZZ& getTestPrime2048() {
	static ZZ prime;
	if (IsZero(prime)) {
		SetSeed(conv<ZZ>(20131028));
		prime = GenPrime_ZZ(2048, 80);
	}
	return prime;
}

static bool checkCase(ExpAlg *algo, const ZZ_p &base, const ZZ &exponent, const char *label) {
	ZZ_p expected = power(base, exponent);
	ZZ_p actual = algo->exp(base, exponent);
	if (actual != expected) {
		cout << " [" << label << ": " << actual << " != " << expected << "] ";
		return false;
	}
	return true;
}

static bool testExpAlg(ExpAlg *algo){


	vector<TestValues> test_values;  // TestValues(prime, base, exponent, result)
	test_values.push_back(TestValues(conv<ZZ>(59), conv<ZZ>(2), conv<ZZ>(4), conv<ZZ>(16)));
	test_values.push_back(TestValues(conv<ZZ>(59), conv<ZZ>("11"), conv<ZZ>("6"), conv<ZZ>(27)));
	test_values.push_back(TestValues(conv<ZZ>("662867092149154843"), conv<ZZ>("13131313131313131"),
		conv<ZZ>("31313131313131313"), conv<ZZ>("312935641032900970")));

	for (auto it = test_values.begin(); it != test_values.end(); ++it) {
		ZZ_p::init(it->prime);
		ZZ_p tmp = algo->exp(conv<ZZ_p>(it->base), it->exponent);
		if (tmp != conv<ZZ_p>(it->result)) {
			cout << tmp << " != " << conv<ZZ_p>(it->result) << endl;
			return false;
		}
	}

	return true;
}

static bool testEdgeCases(ExpAlg *algo) {
	wcout << algo->getAuthor() << "'s " << algo->getMethod() << " (edge):\t";
	try {
		vector<ZZ> primes;
		primes.push_back(conv<ZZ>(2));
		primes.push_back(conv<ZZ>(59));
		primes.push_back(conv<ZZ>("662867092149154843"));

		for (size_t pi = 0; pi < primes.size(); ++pi) {
			ZZ p = primes[pi];
			ZZ_p::init(p);

			vector<ZZ> exps;
			exps.push_back(conv<ZZ>(0));
			exps.push_back(conv<ZZ>(1));
			exps.push_back(conv<ZZ>(2));
			if (p > 3) exps.push_back(conv<ZZ>(3));
			exps.push_back(p - 1);
			if (p > 3) exps.push_back(p - 2);

			vector<ZZ_p> bases;
			bases.push_back(conv<ZZ_p>(0));
			bases.push_back(conv<ZZ_p>(1));
			bases.push_back(conv<ZZ_p>(p - 1));
			if (p > 2) bases.push_back(conv<ZZ_p>(2));
			if (p > 11) bases.push_back(conv<ZZ_p>(11));

			for (size_t bi = 0; bi < bases.size(); ++bi) {
				for (size_t ei = 0; ei < exps.size(); ++ei) {
					if (IsZero(bases[bi]) && IsZero(exps[ei]))
						continue;
					if (!checkCase(algo, bases[bi], exps[ei], "edge")) {
						cout << "TEST FAILED!" << endl;
						return false;
					}
				}
			}
		}
		cout << "test success" << endl;
		return true;
	} catch (int) {
		cout << "\tTEST FAILED! With int exception" << endl;
		return false;
	} catch (const std::exception& e) {
		cout << "\tTEST FAILED! With exception: " << e.what() << endl;
		return false;
	}
}

static bool testLarge2048Bit(ExpAlg *algo) {
	wcout << algo->getAuthor() << "'s " << algo->getMethod() << " (2048-bit):\t";
	try {
		const ZZ& p = getTestPrime2048();
		ZZ_p::init(p);
		SetSeed(conv<ZZ>(20131029));

		ZZ sparse = (conv<ZZ>(1) << 2047) | (conv<ZZ>(1) << 1024) | conv<ZZ>(1);
		ZZ dense = (conv<ZZ>(1) << 2047) - 1;
		ZZ msbOnly = conv<ZZ>(1) << 2047;
		ZZ wider = (conv<ZZ>(1) << 2050) + conv<ZZ>(12345);

		vector<ZZ> exps;
		exps.push_back(sparse);
		exps.push_back(dense);
		exps.push_back(msbOnly);
		exps.push_back(p - 1);
		exps.push_back(wider);
		for (int i = 0; i < 4; ++i) {
			exps.push_back(RandomBits_ZZ(2048));
		}

		for (size_t i = 0; i < exps.size(); ++i) {
			ZZ_p base = random_ZZ_p();
			if (!checkCase(algo, base, exps[i], "2048-bit")) {
				cout << "TEST FAILED!" << endl;
				return false;
			}
		}
		if (!checkCase(algo, conv<ZZ_p>(0), exps[0], "2048-bit base=0") ||
			!checkCase(algo, conv<ZZ_p>(1), exps[1], "2048-bit base=1") ||
			!checkCase(algo, conv<ZZ_p>(p - 1), sparse, "2048-bit base=p-1 odd") ||
			!checkCase(algo, conv<ZZ_p>(p - 1), p - 1, "2048-bit base=p-1 even")) {
			cout << "TEST FAILED!" << endl;
			return false;
		}
		cout << "test success" << endl;
		return true;
	} catch (int) {
		cout << "\tTEST FAILED! With int exception" << endl;
		return false;
	} catch (const std::exception& e) {
		cout << "\tTEST FAILED! With exception: " << e.what() << endl;
		return false;
	}
}

static bool testFixedBaseRepeated(ExpAlgFixedBase *algo) {
	wcout << algo->getAuthor() << "'s " << algo->getMethod() << " (fixed-base repeated):\t";
	try {
		const ZZ& p = getTestPrime2048();
		ZZ_p::init(p);
		SetSeed(conv<ZZ>(20131121));

		ZZ_p base1 = random_ZZ_p();
		ZZ_p base2 = random_ZZ_p();
		ZZ e1 = RandomBits_ZZ(2048);
		ZZ e2 = RandomBits_ZZ(2048);
		ZZ eWider = (conv<ZZ>(1) << 2050) + conv<ZZ>(98765);

		vector<ZZ> exps;
		exps.push_back(conv<ZZ>(0));
		exps.push_back(conv<ZZ>(1));
		exps.push_back(conv<ZZ>(2));
		exps.push_back(e1);
		exps.push_back(e2);
		exps.push_back(e1);
		exps.push_back(p - 1);
		exps.push_back(eWider);

		algo->precalc(base1);
		for (size_t i = 0; i < exps.size(); ++i) {
			if (algo->exp(exps[i]) != power(base1, exps[i])) {
				cout << "TEST FAILED! (base1, idx=" << i << ")" << endl;
				return false;
			}
		}

		algo->precalc(base2);
		for (size_t i = 0; i < exps.size(); ++i) {
			if (algo->exp(exps[i]) != power(base2, exps[i])) {
				cout << "TEST FAILED! (base2, idx=" << i << ")" << endl;
				return false;
			}
		}

		ZZ_p::init(conv<ZZ>(59));
		ZZ_p smallBase = conv<ZZ_p>(7);
		algo->precalc(smallBase);
		for (int e = 0; e <= 58; e += 7) {
			if (algo->exp(conv<ZZ>(e)) != power(smallBase, conv<ZZ>(e))) {
				cout << "TEST FAILED! (smallBase, e=" << e << ")" << endl;
				return false;
			}
		}

		cout << "test success" << endl;
		return true;
	} catch (int) {
		cout << "\tTEST FAILED! With int exception" << endl;
		return false;
	} catch (const std::exception& e) {
		cout << "\tTEST FAILED! With exception: " << e.what() << endl;
		return false;
	}
}

static bool testFixedPowerRepeated(ExpAlgFixedPower *algo) {
	wcout << algo->getAuthor() << "'s " << algo->getMethod() << " (fixed-power repeated):\t";
	try {
		const ZZ& p = getTestPrime2048();
		ZZ_p::init(p);
		SetSeed(conv<ZZ>(20131226));

		vector<ZZ> exps;
		exps.push_back(RandomBits_ZZ(2048));
		exps.push_back(RandomBits_ZZ(2048));
		exps.push_back(conv<ZZ>(0));
		exps.push_back(conv<ZZ>(1));
		exps.push_back(conv<ZZ>(2));

		vector<ZZ_p> bases;
		bases.push_back(conv<ZZ_p>(0));
		bases.push_back(conv<ZZ_p>(1));
		bases.push_back(conv<ZZ_p>(p - 1));
		bases.push_back(random_ZZ_p());
		bases.push_back(random_ZZ_p());

		for (size_t ei = 0; ei < exps.size(); ++ei) {
			algo->precalc(exps[ei]);
			for (size_t bi = 0; bi < bases.size(); ++bi) {
				if (IsZero(bases[bi]) && IsZero(exps[ei]))
					continue;
				if (algo->exp(bases[bi]) != power(bases[bi], exps[ei])) {
					cout << "TEST FAILED! (ei=" << ei << ", bi=" << bi << ")" << endl;
					return false;
				}
			}
		}

		ZZ_p::init(conv<ZZ>(59));
		ZZ smallExps[] = { conv<ZZ>(17), conv<ZZ>(42), conv<ZZ>(0), conv<ZZ>(1) };
		for (size_t ei = 0; ei < 4; ++ei) {
			algo->precalc(smallExps[ei]);
			for (int b = 0; b <= 58; b += 11) {
				if (b == 0 && IsZero(smallExps[ei]))
					continue;
				ZZ_p base = conv<ZZ_p>(b);
				if (algo->exp(base) != power(base, smallExps[ei])) {
					cout << "TEST FAILED! (small ei=" << ei << ", b=" << b << ")" << endl;
					return false;
				}
			}
		}

		cout << "test success" << endl;
		return true;
	} catch (int) {
		cout << "\tTEST FAILED! With int exception" << endl;
		return false;
	} catch (const std::exception& e) {
		cout << "\tTEST FAILED! With exception: " << e.what() << endl;
		return false;
	}
}

static bool testVectorAlgos() {
	bool ok = true;
	cout << "Vector algorithms:" << endl;

	try {
		// 1. Valtonis::ShamirSign
		cout << "  Alex Gusarin's ShamirSign:\t";
		Valtonis::ShamirSign shamirSign;
		vector<ZZ> primes;
		primes.push_back(conv<ZZ>(2));
		primes.push_back(conv<ZZ>(59));
		primes.push_back(getTestPrime2048());
		SetSeed(conv<ZZ>(20131227));

		for (size_t pi = 0; pi < primes.size(); ++pi) {
			ZZ p = primes[pi];
			ZZ_p::init(p);
			bool large = (pi == 2);

			// Vary r upward and downward: 3 -> 2 -> 4 -> 1
			char rList[] = { 3, 2, 4, 1 };
			for (size_t ri = 0; ri < 4; ++ri) {
				char r = rList[ri];
				vector<ZZ_p> xs(r);
				vector<ZZ> ns(r);
				ZZ_p expected = conv<ZZ_p>(1);
				for (char i = 0; i < r; ++i) {
					xs[i] = large ? random_ZZ_p() : conv<ZZ_p>(i + 2);
					ns[i] = large ? RandomBits_ZZ(2048 - i * 300) : conv<ZZ>(i * 7 + 3);
					if (!(IsZero(xs[i]) && IsZero(ns[i])))
						expected *= power(xs[i], ns[i]);
				}
				if (shamirSign.exp(&xs[0], &ns[0], r) != expected) {
					cout << "TEST FAILED! (ShamirSign pi=" << pi << ", r=" << (int)r << ")" << endl;
					ok = false;
				}
			}

			// Edge cases: all zero exps, base=0 with exp>0, base=0 with exp=0, base=1, base=p-1
			{
				ZZ_p xs[3] = { conv<ZZ_p>(0), conv<ZZ_p>(1), conv<ZZ_p>(p - 1) };
				ZZ ns0[3] = { conv<ZZ>(0), conv<ZZ>(0), conv<ZZ>(0) };
				if (shamirSign.exp(xs, ns0, 3) != conv<ZZ_p>(1)) {
					cout << "TEST FAILED! (ShamirSign zero exps)" << endl;
					ok = false;
				}
				ZZ ns1[3] = { conv<ZZ>(5), conv<ZZ>(3), conv<ZZ>(2) };
				if (shamirSign.exp(xs, ns1, 3) != conv<ZZ_p>(0)) {
					cout << "TEST FAILED! (ShamirSign base=0 exp>0)" << endl;
					ok = false;
				}
				ZZ ns2[3] = { conv<ZZ>(0), conv<ZZ>(p - 1), conv<ZZ>(3) };
				ZZ_p exp2 = power(xs[1], ns2[1]) * power(xs[2], ns2[2]);
				if (shamirSign.exp(xs, ns2, 3) != exp2) {
					cout << "TEST FAILED! (ShamirSign base=0 exp=0)" << endl;
					ok = false;
				}
			}
		}
		if (ok) cout << "test success" << endl;

		// 2. dvork1ng::MultiExpUnsigned & MultiExpSigned
		dvork1ng::MultiExpUnsigned multiUnsigned;
		dvork1ng::MultiExpSigned multiSigned;
		ExpAlg* multiPair[] = { &multiUnsigned, &multiSigned };
		for (int mi = 0; mi < 2; ++mi) {
			bool algOk = true;
			wcout << L"  " << multiPair[mi]->getAuthor() << L"'s " << multiPair[mi]->getMethod() << L":\t";
			for (size_t pi = 0; pi < primes.size(); ++pi) {
				ZZ p = primes[pi];
				ZZ_p::init(p);
				bool large = (pi == 2);

				struct PairCase { ZZ_p x; ZZ e; ZZ_p x1; ZZ e1; };
				vector<PairCase> cases;
				cases.push_back({ conv<ZZ_p>(0), conv<ZZ>(0), conv<ZZ_p>(0), conv<ZZ>(0) });
				cases.push_back({ conv<ZZ_p>(0), conv<ZZ>(5), conv<ZZ_p>(1), conv<ZZ>(0) });
				cases.push_back({ conv<ZZ_p>(1), conv<ZZ>(0), conv<ZZ_p>(0), conv<ZZ>(3) });
				cases.push_back({ conv<ZZ_p>(0), conv<ZZ>(0), conv<ZZ_p>(p - 1), conv<ZZ>(3) });
				cases.push_back({ conv<ZZ_p>(p - 1), conv<ZZ>(2), conv<ZZ_p>(p - 1), conv<ZZ>(3) });
				if (large) {
					ZZ sparse = (conv<ZZ>(1) << 2047) | (conv<ZZ>(1) << 1024) | conv<ZZ>(1);
					ZZ dense = (conv<ZZ>(1) << 2047) - 1;
					cases.push_back({ random_ZZ_p(), sparse, random_ZZ_p(), dense });
					cases.push_back({ random_ZZ_p(), RandomBits_ZZ(2048), random_ZZ_p(), RandomBits_ZZ(777) });
					cases.push_back({ random_ZZ_p(), conv<ZZ>(0), random_ZZ_p(), RandomBits_ZZ(2048) });
					cases.push_back({ random_ZZ_p(), RandomBits_ZZ(2048), random_ZZ_p(), conv<ZZ>(0) });
					cases.push_back({ random_ZZ_p(), p - 1, conv<ZZ_p>(p - 1), sparse });
				} else {
					cases.push_back({ conv<ZZ_p>(p > 2 ? 2 : 1), conv<ZZ>(19), conv<ZZ_p>(p > 11 ? 11 : 1), conv<ZZ>(3) });
					cases.push_back({ conv<ZZ_p>(p > 7 ? 7 : 1), conv<ZZ>(1), conv<ZZ_p>(p - 1), conv<ZZ>(p - 1) });
				}

				for (size_t ci = 0; ci < cases.size(); ++ci) {
					const PairCase& c = cases[ci];
					ZZ_p expected = power(c.x, c.e) * power(c.x1, c.e1);
					ZZ_p actual = (mi == 0)
						? multiUnsigned.exp(c.x, c.e, c.x1, c.e1)
						: multiSigned.exp(c.x, c.e, c.x1, c.e1);
					if (actual != expected) {
						cout << "TEST FAILED! (pi=" << pi << ", ci=" << ci << ": " << actual << " != " << expected << ")" << endl;
						algOk = false;
						ok = false;
					}
				}
			}
			if (algOk) cout << "test success" << endl;
		}
	} catch (int) {
		cout << "\tTEST FAILED! With int exception" << endl;
		return false;
	} catch (const std::exception& e) {
		cout << "\tTEST FAILED! With exception: " << e.what() << endl;
		return false;
	}

	return ok;
}

static bool test(ExpAlg *algo){
	bool success = true; // optimistic, yes
	wcout << algo->getAuthor() << "'s " << algo->getMethod() << ":\t";
	try {
		if (testExpAlg(algo)) {
			cout<<"test success"<<endl;
		} else {
			cout<<"TEST FAILED!"<<endl;
			success = false;
		}
	} catch (int e) {
		cout<<"\tTEST FAILED! With exception"<<endl;
		success = false;
	} catch (const std::exception& e) {
		cout<<"\tTEST FAILED! With exception: " << e.what() << endl;
		success = false;
	}
	return success; // lie
}
static bool testAll(vector<ExpAlg*> &algos){
	bool success = true;
	for (unsigned int i = 0; i < algos.size(); ++i){
		success = success && test(algos[i]);
	}
	return success;
}


} /* namespace ExpAlgTests */

#endif /* _EXP_ALG_TESTS_H_ */
