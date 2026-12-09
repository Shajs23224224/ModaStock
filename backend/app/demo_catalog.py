"""Stable reference codes, commercial sizes and colourways for the private demo."""
from itertools import product

PALETTE = {
    "NEG": ("Negro", "#171717"), "BLA": ("Blanco", "#FFFFFF"),
    "BEI": ("Beige", "#D8C3A5"), "AZU": ("Azul", "#315A8A"),
    "GRI": ("Gris", "#808080"), "OLI": ("Oliva", "#697448"),
    "VIN": ("Vino", "#75344D"), "MAR": ("Marfil", "#EEE5CE"),
    "LIL": ("Lila", "#BC9EC8"), "COR": ("Coral", "#DE7565"),
    "MOS": ("Mostaza", "#C09B43"), "PET": ("Petróleo", "#28656E"),
    "IND": ("Índigo", "#354268"), "CHO": ("Chocolate", "#604534"),
    "MEN": ("Menta", "#A7D5BE"), "PLA": ("Plata", "#A4A7AF"),
}
APPAREL = ("XS", "S", "M", "L", "XL", "XXL")
DENIM = ("26", "28", "30", "32", "34", "36", "38")
SHOES = ("35", "36", "37", "38", "39", "40", "41", "42", "43")
ONE = ("Única",)
# Within a family the explicit style number is permanent, independent of display order.
FAMILIES = [
    ("TS", "Camisetas", APPAREL, [
        ("01", "Camiseta de canalé", "MAR VIN"), ("02", "Camiseta raglán", "NEG OLI"),
        ("03", "Camiseta marinera a rayas", "IND COR"), ("04", "Camiseta de cuello alto", "CHO MAR"),
        ("05", "Camiseta henley", "PET BEI"), ("06", "Camiseta sin mangas", "MEN LIL")]),
    ("CM", "Camisas", APPAREL, [
        ("01", "Camisa Oxford", "BLA AZU"), ("02", "Guayabera bordada", "MAR MEN"),
        ("03", "Camisa de franela a cuadros", "VIN OLI"), ("04", "Camisa de cuello cubano", "PET COR"),
        ("05", "Camisa vaquera con broches", "IND NEG"), ("06", "Camisa de popelina", "LIL BLA")]),
    ("PN", "Pantalones", DENIM, [
        ("01", "Jean de bota ancha", "IND NEG"), ("02", "Pantalón cargo ripstop", "OLI BEI"),
        ("03", "Chino de sarga", "CHO BEI"), ("04", "Pantalón de pinzas", "GRI NEG"),
        ("05", "Jean acampanado", "AZU MAR"), ("06", "Pantalón de pana", "MOS VIN")]),
    ("BZ", "Buzos", APPAREL, [
        ("01", "Buzo de cuello redondo", "PET MAR"), ("02", "Buzo con cremallera corta", "GRI NEG"),
        ("03", "Buzo de felpa jaspeada", "LIL GRI"), ("04", "Buzo polar de montaña", "OLI COR"),
        ("05", "Sudadera con capota cruzada", "VIN IND"), ("06", "Buzo de manga caída", "BEI MEN")]),
    ("CH", "Chaquetas", APPAREL, [
        ("01", "Chaqueta bomber", "OLI NEG"), ("02", "Chaqueta de mezclilla", "IND MAR"),
        ("03", "Chaqueta acolchada", "PET VIN"), ("04", "Cortavientos plegable", "COR MEN"),
        ("05", "Sobrecamisa de pana", "CHO MOS"), ("06", "Blazer de dos botones", "GRI BEI")]),
    ("VT", "Vestidos", APPAREL, [
        ("01", "Vestido cruzado midi", "VIN PET"), ("02", "Vestido camisero", "AZU BEI"),
        ("03", "Vestido de tirantes", "COR LIL"), ("04", "Vestido de punto", "CHO MAR"),
        ("05", "Vestido plisado", "IND MEN"), ("06", "Vestido halter", "NEG MOS")]),
    ("FL", "Faldas", APPAREL, [
        ("01", "Falda midi satinada", "OLI VIN"), ("02", "Falda vaquera con abertura", "IND NEG"),
        ("03", "Falda plisada", "MAR AZU"), ("04", "Falda pareo", "COR PET"),
        ("05", "Falda de tablas", "GRI BEI"), ("06", "Falda larga de lino", "MEN MOS")]),
    ("DP", "Deportivos", APPAREL, [
        ("01", "Leggings de compresión", "NEG PET"), ("02", "Short de running", "IND COR"),
        ("03", "Camiseta técnica de malla", "MEN BLA"), ("04", "Top deportivo cruzado", "VIN LIL"),
        ("05", "Jogger con puños", "GRI OLI"), ("06", "Licra de ciclismo", "NEG AZU")]),
    ("TZ", "Tejidos", APPAREL, [
        ("01", "Cárdigan trenzado", "MAR OLI"), ("02", "Suéter de cuello tortuga", "NEG CHO"),
        ("03", "Chaleco de rombos", "VIN BEI"), ("04", "Suéter calado", "LIL MEN"),
        ("05", "Polo de punto", "PET MAR"), ("06", "Cárdigan corto", "COR MOS")]),
    ("CZ", "Calzado", SHOES, [
        ("01", "Tenis de lona", "BLA NEG"), ("02", "Botines Chelsea", "CHO NEG"),
        ("03", "Mocasines de antifaz", "VIN NEG"), ("04", "Sandalias de tiras", "BEI PLA"),
        ("05", "Zapatillas de pista", "MEN AZU"), ("06", "Alpargatas de yute", "MAR IND")]),
    ("BL", "Bolsos", ONE, [
        ("01", "Bolso tote de lona", "MAR OLI NEG"), ("02", "Riñonera urbana", "NEG COR PET"),
        ("03", "Morral enrollable", "IND OLI GRI"), ("04", "Bandolera acolchada", "VIN LIL CHO"),
        ("05", "Cartera de mano", "PLA NEG MAR"), ("06", "Bolso tipo cubo", "BEI MOS CHO")]),
    ("AC", "Accesorios", ONE, [
        ("01", "Gorra de seis paneles", "OLI IND BEI"), ("02", "Bufanda de espiga", "GRI VIN MAR"),
        ("03", "Sombrero pescador", "NEG MEN MOS"), ("04", "Pañuelo estampado", "COR LIL PET"),
        ("05", "Gorro acanalado", "CHO MAR IND"), ("06", "Cinturón trenzado ajustable", "BEI NEG VIN")]),
]


def collection():
    for code, category, sizes, styles in FAMILIES:
        for number, name, colours in styles:
            reference = f"DEMO-{code}-{number}"
            variants = []
            for index, (size, colour) in enumerate(product(sizes, colours.split())):
                size_code = "UNI" if size == "Única" else size
                sku = f"{reference}-{size_code}-{colour}"
                quantity = (index * 7 + int(number) * 3 + ord(code[0])) % 29
                variants.append((size, PALETTE[colour][0], sku, quantity))
            yield dict(name=name, reference=reference, category=category,
                       description=f"{name}. Colores: " + ", ".join(PALETTE[c][0].lower() for c in colours.split()) + ".",
                       variants=variants)
