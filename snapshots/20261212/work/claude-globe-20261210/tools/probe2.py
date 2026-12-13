import sys, math; sys.path.insert(0, 'tools'); import globe as g
rot, dx, dy = [float(v) for v in sys.argv[1:4]]
g.BL[1]['rot'] = math.radians(rot); g.BL[1]['x0'] += dx; g.BL[1]['yc'] += dy
P = [('Cabo San Lucas', -109.9, 22.9), ('Mid Baja W coast', -114.5, 28), ('Tijuana', -117, 32.5), ('Colorado mouth', -114.7, 31.8), ('Santa Fe', -105.9, 35.7), ('Mexico', -99.1, 19.4), ('Acapulco', -99.9, 16.8), ('Guatemala W', -92.2, 14.5), ('Virginia', -76, 37), ('Newfoundland', -52.7, 47.5), ('Recife', -34.9, -8), ('Natal', -35.2, -5.8), ('Quito', -78.5, -0.2), ('Chan Chan', -79.1, -8.1), ('Kuelap', -77.9, -6.4), ('Belem', -48.5, -1.4), ('Nuuk', -51.7, 64.2), ('Disko', -53, 69.2), ('York Factory', -92.3, 57), ('Churchill', -94.2, 58.8), ('Edmonton', -113.5, 53.5), ('Cape Farewell', -43.9, 59.8), ('Lisbon', -9.1, 38.7), ('Ireland', -10, 52), ('Freetown', -13.2, 8.5), ('Dakar', -17.4, 14.7), ('Azores W', -31.2, 39.4), ('Cape Verde W', -25.3, 17)]
for n, lo, la in P:
    X, Y = g.fwd(lo, la); f = '' if (0 <= X < 3400 and 0 <= Y < 1750) else '  OFF'; print(f'{n:17s}{float(X):7.0f}{float(Y):7.0f}{f}')
