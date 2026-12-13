import sys, math; sys.path.insert(0, 'tools'); import globe as g
s, yo, ya, ro, ra = [float(v) for v in sys.argv[1:6]]
g.R = 1060 * s; g.BL[1].update(x0=395 * s, yc=ya, rot=math.radians(ra)); g.BL[2].update(x0=1895 * s, yc=yo, rot=math.radians(ro))
P = [('Tromso', 19, 69.7), ('North Cape', 25.8, 71.1), ('Lofoten', 14, 68.2), ('Trondheim', 10.4, 63.4), ('Reykjavik', -21.9, 64.1), ('Akureyri', -18.1, 65.7), ('Arkhangelsk', 40.5, 64.5), ('Oulu', 25.5, 65), ('Kola', 33, 68.9), ('Pechora', 54, 66), ('Lisbon', -9.1, 38.7), ('Virginia', -76, 37), ('Newfoundland', -52.7, 47.5), ('Ireland W', -10, 52),
     ('Mogadishu', 45.3, 2), ('Kilwa', 39.5, -9), ('Mbanza Kongo', 14.2, -6.3), ('Benin', 5.6, 6.3), ('Lalibela', 39, 12), ('Lima', -77, -12), ('Kuelap', -77.9, -6.4), ('Chan Chan', -79.1, -8.1), ('Quito', -78.5, -0.2), ('Recife', -34.9, -8), ('Belem', -48.5, -1.4), ('Santa Fe', -105.9, 35.7), ('Mexico', -99.1, 19.4), ('York Factory', -92.3, 57), ('Quebec', -71.2, 46.8), ('Nuuk', -51.7, 64.2),
     ('Delhi', 77.2, 28.6), ('Calcutta', 88.3, 22.6), ('Samarkand', 67, 39.6), ('Kashgar', 76, 39.5), ('Ceylon', 80.6, 7.9), ('Lhasa', 91.1, 29.6), ('Pagan', 94.9, 21.2), ('Karakorum', 102.8, 47.2)]
off = []
for n, lo, la in P:
    X, Y = g.fwd(lo, la); f = '' if (0 <= X < 3400 and 0 <= Y < 1540) else '  OFF'; print(f'{n:13s} {float(X):7.0f} {float(Y):7.0f}{f}')
