"""Synthetic name cards. Pairings are made up, with no personal data."""

CARDS = {
    "en": (
        "Tarah Avery Glen Oscar Lucien Hazel River Dana Vera Iris",
        """Amberton Hawthorne Westport Fairview Ridgemont Parkside Crestwood Brookville
        Lakeview Linwood Easton Kensington Covewood Rockton Highbury Riverton
        Oakdale Springvale Bridgewater Stonefield Dryden Fernbank Montford
        Arcadia Windermere""",
    ),
    "ru": (
        "Яна Лариса Михаил Фёдор Олег Егор Юлия Кирилл Глеб Татьяна",
        """Архангельск Белгород Воронеж Гатчина Дмитров Елабуга Жуковский
        Зеленоград Иваново Казань Липецк Москва Нальчик Омск Псков Рязань
        Сочи Тверь Уфа Фрязино Хабаровск Чита Шахты Ярославль Тула""",
    ),
    "el": (
        "Μαρία Πέτρος Άννα Αντώνης Γιώργος Δήμητρα Σοφία Κώστας Ιωάννα Βασίλης",
        """Πάτρα Βόλος Καβάλα Λάρισα Κόρινθος Ρόδος Χανιά Πρέβεζα Ναύπλιο
        Κέρκυρα Λευκάδα Ιωάννινα Καλαμάτα Τρίπολη Σπάρτη Βέροια Καστοριά
        Σέρρες Ξάνθη Αγρίνιο Δράμα Πύργος Σάμος Θήβα Σητεία""",
    ),
    "vi": (
        "Trần Phạm Đinh Võ Vũ Đặng Bùi Đào Hoàng Tạ",
        """An Anh Bình Chi Cường Duy Giang Hoa Hạnh Hùng Khôi Lan Linh
        Mai Minh Nga Nhung Phương Quang Sơn Thảo Trang Trúc Tâm Vinh""",
    ),
}


def cards(lang):
    first, last = CARDS[lang]
    values = [a + " " + b for a in first.split() for b in last.split()]
    assert len(set(values)) == 250
    return values
