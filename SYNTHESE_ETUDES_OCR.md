# Reconnaissance OCR de texte alphanumérique déformé

Les études sur les CAPTCHA textuels distinguent deux difficultés. Le moteur doit repérer les limites des caractères, puis reconnaître leur forme malgré la rotation, le chevauchement ou le bruit. Dans notre benchmark local, l’augmentation de la difficulté réduit la reconnaissance des chaînes complètes. Le prétraitement combiné testé ne compense pas cette baisse.

## Résultats des études

- **Bursztein, Martin et Mitchell, ACM CCS 2011.** Les auteurs évaluent 15 systèmes de CAPTCHA textuels avec une même démarche expérimentale. Leur étude met en évidence l’importance de la segmentation et montre que son efficacité dépend de la façon dont les caractères et les éléments parasites sont agencés. Dans notre générateur, l’espacement et les lignes d’interférence méritent donc d’être étudiés séparément. [Article original](https://elie.net/static/files/text-based-captcha-strengths-and-weaknesses/text-based-captcha-strengths-and-weaknesses-paper.pdf)
- **Bursztein, Aigrain, Moscicki et Mitchell, USENIX WOOT 2014.** L’étude évalue un modèle qui traite conjointement la segmentation et la reconnaissance. Les résultats montrent que des caractères qui se touchent restent reconnaissables par un modèle adapté. Le niveau de difficulté observé avec Tesseract dépend donc du moteur utilisé. [Article et résumé USENIX](https://www.usenix.org/conference/woot14/workshop-program/presentation/bursztein)
- **Smith, ICDAR 2007.** L’article fondateur de Tesseract décrit le repérage des lignes, le traitement des caractères accolés et l’évaluation par erreurs de caractères et de mots. Il fournit un contexte historique pour interpréter les erreurs OCR. Ses mesures portent sur des documents et sur une ancienne version du moteur. [Article original](https://tesseract-ocr.github.io/docs/tesseracticdar2007.pdf)
- **Baek et al., ICCV 2019.** Les auteurs montrent que les différences entre jeux de données compliquent la comparaison des modèles de reconnaissance de texte dans des scènes. Leur protocole unifié compare la précision, la vitesse et la mémoire dans des conditions communes. Pour notre projet, la comparaison la plus directe consiste à appliquer les variantes de prétraitement aux mêmes images et à conserver les mêmes métriques. [Article des auteurs](https://arxiv.org/abs/1904.01906)

## Comparaison avec nos résultats

Nous avons utilisé Tesseract 5.5.0 sur des images synthétiques locales, avec 20 images par condition et la graine 42. La correspondance exacte exige une chaîne entièrement correcte. Le score par caractère correspond à la moyenne de la similarité calculée à partir de la distance de Levenshtein normalisée par la longueur de la chaîne la plus longue. [Résultats locaux](benchmark-seed42.json)

| Difficulté | Correspondance exacte sans prétraitement | Avec prétraitement combiné | Score par caractère sans prétraitement | Avec prétraitement combiné |
|---|---:|---:|---:|---:|
| Facile | 35 % | 35 % | 86,7 % | 84,2 % |
| Moyenne | 15 % | 5 % | 62,0 % | 55,0 % |
| Difficile | 0 % | 0 % | 41,4 % | 28,8 % |

Au niveau difficile, le score par caractère de 41,4 % sans prétraitement révèle une reconnaissance partielle que le taux de correspondance exacte ne montre pas. Le prétraitement combiné réduit le score par caractère aux trois niveaux et augmente le temps moyen de 2,5 à 6,0 ms selon le niveau. Ces mesures portent sur les réglages testés et 20 images par condition. Comme les trois niveaux modifient plusieurs facteurs à la fois, les comparaisons où une seule transformation change sont nécessaires pour étudier son effet. [Rapport des 34 conditions](benchmark-seed42.html)
