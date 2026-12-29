class Solution:
    def detectCapitalUse(self, word):
        """
        :type word: str
        :rtype: bool
        """

        start = 1 if word[0].isupper() else 0

        for i in range(1, len(word)):
            if not (word[start].isupper() and word[i].isupper() or word[start].islower() and word[i].islower()) :
                return False

        return True



print(Solution().detectCapitalUse("Aaaadadasd"))


