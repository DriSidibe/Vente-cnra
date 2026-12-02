
from django.db import models
from django.conf import settings
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator




class UserProfile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    api_key = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    api_key_expiration_datetime= models.DateTimeField(
        blank=True,
        null=True
    )

# =====================================================
# 1. UTILISATEUR
# =====================================================

class Utilisateur(models.Model):
    matriculeutilisa = models.BigAutoField(primary_key=True)

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profil_cnra"
    )

    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username


# =====================================================
# 2. PERSONNEL
# =====================================================

class Personnel(models.Model):
    matriculeperso = models.BigAutoField(primary_key=True)
    nom_prenom = models.CharField(max_length=150)
    fonction = models.CharField(max_length=100)
    contactperso = models.CharField(max_length=30)
    email = models.EmailField(unique=True, null=True, blank=True)
    actif = models.BooleanField(default=True)

    def __str__(self):
        return self.nom_prenom


# =====================================================
# 3. CLIENT
# =====================================================

class Client(models.Model):
    codeclient = models.CharField(
        max_length=20,
        primary_key=True
    )

    nom_prenom = models.CharField(max_length=150)
    contact = models.CharField(max_length=30)
    email = models.EmailField(unique=True, null=True, blank=True)
    region = models.CharField(max_length=100)
    cni = models.CharField(max_length=50, unique=True, null=True, blank=True)
    adresse = models.TextField(null=True, blank=True)

    date_creation = models.DateTimeField(auto_now_add=True)

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clients"
    )

    def __str__(self):
        return f"{self.codeclient} - {self.nom_prenom}"


# =====================================================
# 4. CATEGORIE DE PRODUIT
# =====================================================

class CategorieProduit(models.Model):
    id_categorie = models.BigAutoField(primary_key=True)
    nom_categorie = models.CharField(max_length=100, unique=True)
    description = models.TextField(null=True, blank=True)
    actif = models.BooleanField(default=True)

    def __str__(self):
        return self.nom_categorie


# =====================================================
# 5. PRODUIT
# =====================================================

class Produit(models.Model):
    codeproduit = models.CharField(
        max_length=30,
        primary_key=True
    )

    designationprod = models.CharField(max_length=200)
    description = models.TextField(null=True, blank=True)

    categorie = models.ForeignKey(
        CategorieProduit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="produits"
    )

    prix_unitaire_local = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        default=0,
        validators=[MinValueValidator(0)]
    )

    prix_unitaire_externe = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        default=0,
        validators=[MinValueValidator(0)]
    )

    stockdisponible = models.PositiveIntegerField(default=0)
    seuil_alerte = models.PositiveIntegerField(default=0)
    actif = models.BooleanField(default=True)

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="produits"
    )

    def __str__(self):
        return f"{self.codeproduit} - {self.designationprod}"


# =====================================================
# 6. CONTRAT
# =====================================================

class Contrat(models.Model):

    TYPE_VENTE = [
        ("LOCAL", "Vente locale"),
        ("EXTERNE", "Vente externe"),
    ]

    MODE_PAIEMENT = [
        ("ESPECES", "Espèces"),
        ("CHEQUE", "Chèque"),
        ("VIREMENT", "Virement bancaire"),
        ("MOBILE_MONEY", "Mobile Money"),
    ]

    STATUT = [
        ("EN_ATTENTE", "En attente"),
        ("EN_COURS", "En cours"),
        ("PAYE", "Payé"),
        ("ANNULE", "Annulé"),
    ]

    numcontrat = models.CharField(
        max_length=30,
        primary_key=True
    )

    datecontrat = models.DateTimeField(auto_now_add=True)

    typevente = models.CharField(
        max_length=20,
        choices=TYPE_VENTE
    )

    modepaiement = models.CharField(
        max_length=30,
        choices=MODE_PAIEMENT,
        null=True,
        blank=True
    )

    frais_timbre = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        default=0
    )

    montant_total = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        default=0
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT,
        default="EN_ATTENTE"
    )

    observation = models.TextField(null=True, blank=True)

    client = models.ForeignKey(
        Client,
        on_delete=models.PROTECT,
        related_name="contrats"
    )

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contrats"
    )
@property
def cumul_versement(self):
    from django.db.models import Sum

    total = self.versements.aggregate(
        total=Sum("montant_verse")
    )["total"]

    return total or 0
    def __str__(self):
        return self.numcontrat
    

# =====================================================
# 7. LIGNE DE CONTRAT
# =====================================================

class LigneContrat(models.Model):

    id_ligne_contrat = models.BigAutoField(primary_key=True)

    contrat = models.ForeignKey(
        Contrat,
        on_delete=models.CASCADE,
        related_name="lignes"
    )

    produit = models.ForeignKey(
        Produit,
        on_delete=models.PROTECT,
        related_name="lignes_contrat"
    )

    quantite = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    prix_unitaire = models.DecimalField(
        max_digits=14,
        decimal_places=0
    )

    montant_ligne = models.DecimalField(
        max_digits=14,
        decimal_places=0
    )

    # Quantité totale déjà livrée
    cumul_livraison = models.PositiveIntegerField(
        default=0
    )

    # Date de la dernière livraison
    date_livraison = models.DateTimeField(
        null=True,
        blank=True
    )

    # Indique si la ligne est entièrement livrée
    honore = models.BooleanField(
        default=False
    )

    def actualiser_livraison(self):

        from django.db.models import Sum
        from django.utils import timezone

        total_livre = LigneLivraison.objects.filter(
            ligne_contrat=self,
            livraison__statut="LIVREE"
        ).aggregate(
            total=Sum("quantitelivree")
        )["total"] or 0

        self.cumul_livraison = total_livre

        self.honore = total_livre >= self.quantite

        derniere_livraison = Livraison.objects.filter(
            statut="LIVREE",
            lignes__ligne_contrat=self
        ).order_by("-datelivraison").first()

        self.date_livraison = (
            derniere_livraison.datelivraison
            if derniere_livraison
            else None
        )

        self.save(
            update_fields=[
                "cumul_livraison",
                "date_livraison",
                "honore"
            ]
        )

    def save(self, *args, **kwargs):

        self.montant_ligne = self.quantite * self.prix_unitaire

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.contrat} - {self.produit}"


# =====================================================
# 8. VERSEMENT
# =====================================================

class Versement(models.Model):

    MODE_PAIEMENT = [
        ("ESPECES", "Espèces"),
        ("CHEQUE", "Chèque"),
        ("VIREMENT", "Virement bancaire"),
        ("MOBILE_MONEY", "Mobile Money"),
    ]

    numversement = models.CharField(
        max_length=30,
        primary_key=True
    )

    dateversement = models.DateField(auto_now_add=True)
    heureversement = models.TimeField(null=True, blank=True)

    montant_verse = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        validators=[MinValueValidator(1)]
    )

    modepaiement = models.CharField(
        max_length=30,
        choices=MODE_PAIEMENT
    )

    reference_paiement = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    lieupaiement = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    observation = models.TextField(null=True, blank=True)

    contrat = models.ForeignKey(
        Contrat,
        on_delete=models.PROTECT,
        related_name="versements"
    )

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="versements"
    )

    personnel = models.ForeignKey(
        Personnel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="versements"
    )

    def __str__(self):
        return self.numversement


# =====================================================
# 9. LIVRAISON
# =====================================================

class Livraison(models.Model):

    STATUT = [
        ("EN_PREPARATION", "En préparation"),
        ("EN_COURS", "En cours"),
        ("LIVREE", "Livrée"),
        ("ANNULEE", "Annulée"),
    ]

    numlivraison = models.CharField(
        max_length=30,
        primary_key=True
    )

    datelivraison = models.DateTimeField(auto_now_add=True)

    statut = models.CharField(
        max_length=30,
        choices=STATUT,
        default="EN_PREPARATION"
    )

    adresse_livraison = models.TextField(
        null=True,
        blank=True
    )

    observation = models.TextField(null=True, blank=True)

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="livraisons"
    )

    personnel = models.ForeignKey(
        Personnel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="livraisons"
    )

    contrat = models.ForeignKey(
        Contrat,
        on_delete=models.PROTECT,
        related_name="livraisons"
    )

    def __str__(self):
        return self.numlivraison


# =====================================================
# 10. LIGNE DE LIVRAISON
# =====================================================

class LigneLivraison(models.Model):

    id_ligne_livraison = models.BigAutoField(primary_key=True)

    livraison = models.ForeignKey(
        Livraison,
        on_delete=models.CASCADE,
        related_name="lignes"
    )

    ligne_contrat = models.ForeignKey(
        LigneContrat,
        on_delete=models.PROTECT,
        related_name="lignes_livraison"
    )

    quantitelivree = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    def __str__(self):
        return f"{self.livraison} - {self.ligne_contrat.produit}"


# =====================================================
# 11. BON DE LIVRAISON
# =====================================================

class BonLivraison(models.Model):

    idbonlivre = models.BigAutoField(primary_key=True)

    numero_bon = models.CharField(
        max_length=30,
        unique=True
    )

    date_emission = models.DateTimeField(auto_now_add=True)

    livraison = models.OneToOneField(
        Livraison,
        on_delete=models.PROTECT,
        related_name="bon_livraison"
    )

    observation = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.numero_bon


# =====================================================
# 12. MOUVEMENT DE STOCK
# =====================================================

class MouvementStock(models.Model):

    NATURE = [
        ("ENTREE", "Entrée en stock"),
        ("SORTIE", "Sortie de stock"),
        ("AJUSTEMENT", "Ajustement de stock"),
    ]

    SENS = [
        ("ENTREE", "Entrée"),
        ("SORTIE", "Sortie"),
    ]

    id_mouvement = models.BigAutoField(primary_key=True)

    date_mouvement = models.DateTimeField(auto_now_add=True)

    nature = models.CharField(
        max_length=20,
        choices=NATURE
    )

    sens = models.CharField(
        max_length=20,
        choices=SENS
    )

    quantite = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    provenance = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    observation = models.TextField(null=True, blank=True)

    produit = models.ForeignKey(
        Produit,
        on_delete=models.PROTECT,
        related_name="mouvements_stock"
    )

    contrat = models.ForeignKey(
        Contrat,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mouvements_stock"
    )

    livraison = models.ForeignKey(
        Livraison,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mouvements_stock"
    )

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mouvements_stock"
    )

    def __str__(self):
        return f"{self.produit} - {self.nature} - {self.quantite}"
