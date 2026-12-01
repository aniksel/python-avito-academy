from math import log


class CountVectorizer:
    def __init__(self, lowercase=True, ngram_size=1):
        self.lowercase = lowercase
        self.ngram_size = ngram_size
        self._vocabulary = {}
        self._ready = False

    @property
    def vocabulary(self):
        return self._vocabulary

    @vocabulary.setter
    def vocabulary(self, words):
        self._vocabulary = words.copy()
        self._ready = bool(words)

    @vocabulary.deleter
    def vocabulary(self):
        self._vocabulary = {}
        self._ready = False

    def add_word(self, word):
        if word not in self.vocabulary:
            self.vocabulary[word] = len(self.vocabulary)
        return self.vocabulary[word]

    def tokenize(self, text):
        if self.lowercase:
            text = text.lower()
        words = text.split()
        tokens = []
        for i in range(len(words) - self.ngram_size + 1):
            tokens.append(" ".join(words[i:i + self.ngram_size]))
        return tokens

    def fit(self, corpus):
        tokens = []
        for text in corpus:
            tokens.extend(self.tokenize(text))

        if not tokens:
            raise ValueError("В корпусе нет токенов")

        self._vocabulary = {}
        for word in tokens:
            self.add_word(word)
        self._ready = True
        return self

    def transform(self, corpus):
        if not self._ready:
            raise RuntimeError("Сначала обучите модель или задайте словарь")

        matrix = []
        for text in corpus:
            row = [0] * len(self.vocabulary)
            for word in self.tokenize(text):
                if word in self.vocabulary:
                    row[self.vocabulary[word]] += 1
            matrix.append(row)
        return matrix

    def get_feature_names(self):
        return sorted(self.vocabulary, key=self.vocabulary.get)

    def fit_transform(self, corpus):
        corpus = list(corpus)
        return self.fit(corpus).transform(corpus)

    def to_dict(self):
        return {
            "lowercase": self.lowercase,
            "ngram_size": self.ngram_size,
            "vocabulary": self.vocabulary.copy(),
        }

    @classmethod
    def from_dict(cls, state):
        model = cls(
            lowercase=state["lowercase"], ngram_size=state["ngram_size"]
        )
        model.vocabulary = state["vocabulary"]
        return model


class BinaryVectorizer(CountVectorizer):
    def transform(self, corpus):
        matrix = super().transform(corpus)
        for row in matrix:
            for index, count in enumerate(row):
                row[index] = int(count > 0)
        return matrix


class TfidfVectorizer(CountVectorizer):
    def __init__(self, lowercase=True, use_idf=True):
        super().__init__(lowercase=lowercase)
        self.use_idf = use_idf
        self._idf = []

    @classmethod
    def from_config(cls, config):
        return cls(
            lowercase=config.get("lowercase", True),
            use_idf=config.get("use_idf", True),
        )

    @property
    def idf(self):
        return self._idf.copy()

    def fit(self, corpus):
        corpus = list(corpus)
        super().fit(corpus)
        self._idf = []

        if self.use_idf:
            counts = super().transform(corpus)
            for column in zip(*counts):
                document_frequency = sum(count > 0 for count in column)
                weight = log((len(corpus) + 1) / (document_frequency + 1)) + 1
                self._idf.append(weight)

        return self

    def transform(self, corpus):
        matrix = super().transform(corpus)
        for row in matrix:
            # Если известных слов нет, строка останется нулевой
            word_count = sum(row) or 1
            for index, count in enumerate(row):
                row[index] = count / word_count
                if self.use_idf:
                    row[index] *= self._idf[index]
        return matrix


class KeywordExtractor:
    def __init__(self, vectorizer, top_n=3):
        self.vectorizer = vectorizer
        self.top_n = top_n

    @property
    def top_n(self):
        return self._top_n

    @top_n.setter
    def top_n(self, value):
        if type(value) is not int or value <= 0:
            raise ValueError("top_n должен быть положительным целым числом")
        self._top_n = value

    def fit(self, corpus):
        self.vectorizer.fit(corpus)
        return self

    def extract(self, corpus):
        matrix = self.vectorizer.transform(corpus)
        words = self.vectorizer.get_feature_names()
        result = []
        for row in matrix:
            keywords = [
                (word, weight) for word, weight in zip(words, row)
                if weight > 0
            ]
            keywords.sort(key=lambda pair: (-pair[1], pair[0]))
            result.append(keywords[:self.top_n])
        return result


TRAIN_CORPUS = [
    "Марс сигнал сигнал",
    "Марс пыль",
    "Марс сигнал антенна",
]

CHECK_CORPUS = [
    "СИГНАЛ шум сигнал",
    "антенна пыль",
    "марс марс марс",
    "комета",
    "",
]


def demo():
    # Считаем TF-IDF и проверяем, что idf возвращает копию списка
    print("1. Веса TF-IDF")
    tfidf = TfidfVectorizer.from_config({})
    train_matrix = tfidf.fit_transform(TRAIN_CORPUS)
    idf = tfidf.idf
    print("Слова:", tfidf.get_feature_names())
    print("IDF:", idf)
    print("Обучающая матрица:", train_matrix)
    print("Проверочная матрица:", tfidf.transform(CHECK_CORPUS))
    idf.clear()
    print("IDF после очистки копии:", tfidf.idf)

    # Сначала сохраняем регистр и считаем только TF, затем меняем словарь
    print("\n2. Настройки и новый fit()")
    tf = TfidfVectorizer.from_config({"lowercase": False, "use_idf": False})
    tf_matrix = tf.fit_transform(["Марс марс", "МАРС сигнал"])
    print("Слова с учётом регистра:", tf.get_feature_names())
    print("IDF при use_idf=False:", tf.idf)
    print("Матрица TF:", tf_matrix)
    tfidf.fit(["Венера облака"])
    print("Слова после повторного fit():", tfidf.get_feature_names())
    print("IDF после повторного fit():", tfidf.idf)
    print("Новая матрица:", tfidf.transform(["Марс Венера облака"]))

    # Переобучаем векторизатор и меняем лимит ключевых слов
    print("\n3. Ключевые слова")
    extractor = KeywordExtractor(tfidf, top_n=2).fit(TRAIN_CORPUS)
    print("top_n=2:", extractor.extract(CHECK_CORPUS))
    extractor.top_n = 1
    print("top_n=1:", extractor.extract(CHECK_CORPUS))
    try:
        extractor.top_n = 0
    except ValueError as error:
        print("Ошибка при top_n=0:", error)


if __name__ == "__main__":
    demo()
