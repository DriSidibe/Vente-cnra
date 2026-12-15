
from decimal import Decimal

from django.db import models, transaction
from django.db.models import Q
from django.contrib.auth.models import (
    AbstractBaseUser,
    PermissionsMixin,
    BaseUserManager,
)
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator,
)
from django.core.exceptions import ValidationError
from django.utils import timezone


# ==========================================================
# 1. GESTIONNAIRE DES UTILISATEURS
# ==========================================================

class UtilisateurManager(BaseUserManager):

    def create_user(self, nom_utilisateur, password=None, **extra_fields):
        if not nom_utilisateur:
            raise ValueError("Le nom d'utilisateur est obligatoire.")

        utilisateur = self.model(
            nom_utilisateur=nom_utilisateur,
            **extra_fields
        )

        if password:
            utilisateur.set_password(password)
        else:
            utilisateur.set_unusable_password()

        utilisateur.save(using=self._db)
        return utilisateur

    def create_superuser(self, nom_utilisateur, password=None, **extra_fields):
        extra_fields.setdefault("est_actif", True)
        extra_fields.setdefault("acces_administration", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_superuser") is not True:
            raise ValueError(
                "Le super administrateur doit avoir is_superuser=True."
            )

        if extra_fields.get("acces_administration") is not True:
            raise ValueError(
                "Le super administrateur doit avoir accès à l'administration."
            )

        return self.create_user(
            nom_utilisateur,
            password,
            **extra_fields
        )


# ==========================================================
# 2. UTILISATEUR
# ==========================================================

class Utilisateur(AbstractBaseUser, PermissionsMixin):

    idUtilisateur = models.AutoField(primary_key=True)

    nom_utilisateur = models.CharField(
        max_length=150,
        unique=True
    )

    password = models.CharField(
        max_length=128,
        db_column="mot_de_passe"
    )

    prenom = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    nom = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    courriel = models.EmailField(
        max_length=254,
        null=True,
        blank=True
    )

    est_actif = models.BooleanField(default=True)

    acces_administration = models.BooleanField(default=False)

    last_login = models.DateTimeField(
        null=True,
        blank=True,
        db_column="derniere_connexion"
    )

    date_creation = models.DateTimeField(
        default=timezone.now
    )

    objects = UtilisateurManager()

    USERNAME_FIELD = "nom_utilisateur"
    REQUIRED_FIELDS = []

    @property
    def is_active(self):
        return self.est_actif

    @is_active.setter
    def is_active(self, value):
        self.est_actif = value

    @property
    def is_staff(self):
        return self.acces_administration

    @is_staff.setter
    def is_staff(self, value):
        self.acces_administration = value

    @property
    def username(self):
        return self.nom_utilisateur

    @property
    def first_name(self):
        return self.prenom or ""

    @property
    def last_name(self):
        return self.nom or ""

    @property
    def email(self):
        return self.courriel or ""

    def get_full_name(self):
        return f"{self.prenom or ''} {self.nom or ''}".strip()

    def get_short_name(self):
        return self.prenom or self.nom_utilisateur

    def __str__(self):
        return self.nom_utilisateur

    class Meta:
        db_table = "UTILISATEUR"
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering = ["nom_utilisateur"]


# ==========================================================
# 3. PROFIL UTILISATEUR
# ==========================================================

class ProfilUtilisateur(models.Model):

    idProfil = models.AutoField(primary_key=True)

    user = models.OneToOneField(
        Utilisateur,
        on_delete=models.CASCADE,
        related_name="profil",
        db_column="matricule_utilisateur"
    )

    api_key = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True
    )

    date_expiration_cle_api = models.DateTimeField(
        null=True,
        blank=True
    )

    fonction = models.CharField(max_length=150)

    contact_profil = models.CharField(max_length=30)

    def __str__(self):
        return f"Profil de {self.user.nom_utilisateur}"

    class Meta:
        db_table = "PROFIL_UTILISATEUR"
        verbose_name = "Profil utilisateur"
        verbose_name_plural = "Profils utilisateurs"


# ==========================================================
# 4. CLIENT
# ==========================================================

class Client(models.Model):

    idClient = models.AutoField(primary_key=True)

    code_client = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )

    nom_prenom = models.CharField(max_length=150)

    contact = models.CharField(max_length=30)

    courriel = models.EmailField(
        max_length=254,
        null=True,
        blank=True
    )

    region = models.CharField(max_length=100)

    numero_cni = models.CharField(
        max_length=50,
        null=True,
        blank=True
    )

    adresse = models.TextField(
        null=True,
        blank=True
    )

    date_creation = models.DateTimeField(
        default=timezone.now
    )

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.PROTECT,
        related_name="clients",
        db_column="idUtilisateur"
    )

    def __str__(self):
        return f"{self.code_client} - {self.nom_prenom}"

    class Meta:
        db_table = "CLIENT"
        verbose_name = "Client"
        verbose_name_plural = "Clients"
        ordering = ["nom_prenom"]


# ==========================================================
# 5. CATEGORIE PRODUIT
# ==========================================================

class CategorieProduit(models.Model):

    idCategorie = models.AutoField(primary_key=True)

    nom_categorie = models.CharField(
        max_length=100,
        unique=True
    )

    description = models.TextField(
        null=True,
        blank=True
    )

    actif = models.BooleanField(default=True)

    def __str__(self):
        return self.nom_categorie

    class Meta:
        db_table = "CATEGORIE_PRODUIT"
        verbose_name = "Catégorie de produit"
        verbose_name_plural = "Catégories de produits"
        ordering = ["nom_categorie"]


# ==========================================================
# 6. PRODUIT
# ==========================================================

class Produit(models.Model):

    Id_Produit = models.AutoField(primary_key=True)

    categorie = models.ForeignKey(
        CategorieProduit,
        on_delete=models.PROTECT,
        related_name="produits",
        db_column="idCategorie"
    )

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.PROTECT,
        related_name="produits_crees",
        db_column="idUtilisateur"
    )

    code_produit = models.CharField(
        max_length=30,
        unique=True
    )

    designation = models.CharField(max_length=150)

    description = models.TextField(
        null=True,
        blank=True
    )

    stock_disponible = models.PositiveIntegerField(default=0)

    seuil_alerte = models.PositiveIntegerField(default=0)

    actif = models.BooleanField(default=True)

    @property
    def stock_faible(self):
        return self.stock_disponible <= self.seuil_alerte

    def __str__(self):
        return f"{self.code_produit} - {self.designation}"

    class Meta:
        db_table = "PRODUIT"
        verbose_name = "Produit"
        verbose_name_plural = "Produits"
        ordering = ["designation"]
        constraints = [
            models.CheckConstraint(
                condition=Q(stock_disponible__gte=0),
                name="produit_stock_positif"
            ),
            models.CheckConstraint(
                condition=Q(seuil_alerte__gte=0),
                name="produit_seuil_positif"
            ),
        ]


# ==========================================================
# 7. DETAIL PRODUIT
# ==========================================================

class DetailProduit(models.Model):

    idDetailproduit = models.AutoField(primary_key=True)

    prix_unitaire_local = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))]
    )

    prix_unitaire_externe = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))]
    )

    def __str__(self):
        return (
            f"Tarifs local : {self.prix_unitaire_local} | "
            f"externe : {self.prix_unitaire_externe}"
        )

    class Meta:
        db_table = "DETAIL_PRODUIT"
        verbose_name = "Détail produit"
        verbose_name_plural = "Détails produits"
        constraints = [
            models.CheckConstraint(
                condition=Q(prix_unitaire_local__gte=0),
                name="detail_prix_local_positif"
            ),
            models.CheckConstraint(
                condition=Q(prix_unitaire_externe__gte=0),
                name="detail_prix_externe_positif"
            ),
        ]


# ==========================================================
# 8. PRODUIT DETAIL PRODUIT
# ==========================================================

class ProduitDetailProduit(models.Model):

    IdProduitDetailProduit = models.AutoField(primary_key=True)

    detail_produit = models.ForeignKey(
        DetailProduit,
        on_delete=models.PROTECT,
        related_name="produits_associes",
        db_column="idDetailproduit"
    )

    produit = models.ForeignKey(
        Produit,
        on_delete=models.PROTECT,
        related_name="tarifs",
        db_column="idProduit"
    )

    date_debut = models.DateField()

    date_fin = models.DateField(
        null=True,
        blank=True
    )

    est_promotion = models.BooleanField(default=False)

    def clean(self):
        super().clean()

        if (
            self.date_fin
            and self.date_debut
            and self.date_fin < self.date_debut
        ):
            raise ValidationError({
                "date_fin": (
                    "La date de fin doit être supérieure "
                    "ou égale à la date de début."
                )
            })

    def __str__(self):
        return f"{self.produit.designation} - {self.date_debut}"

    class Meta:
        db_table = "PRODUIT_DETAILPRODUIT"
        verbose_name = "Tarif du produit"
        verbose_name_plural = "Tarifs des produits"
        ordering = ["-date_debut"]


# ==========================================================
# 9. CONTRAT
# ==========================================================

class Contrat(models.Model):
    class Etat(models.TextChoices):
        ANNULE = "ANNULE", "Annule"
        ACTIF = "ACTIF", "Actif"

    class TypeVente(models.TextChoices):
        LOCAL = "LOCAL", "Local"
        EXTERNE = "EXTERNE", "Externe"

    class ModePaiement(models.TextChoices):
        ESPECES = "ESPECES", "Espèces"
        CHEQUE = "CHEQUE", "Chèque"
        VIREMENT = "VIREMENT", "Virement"
        MOBILE_MONEY = "MOBILE_MONEY", "Mobile Money"
        WAVE = "WAVE", "Wave"

    class Statut(models.TextChoices):
        EN_COURS = "EN_COURS", "En cours"
        HONORE = "HONORE", "Honoré"
        ANNULE = "ANNULE", "Annulé"

    idContrat = models.AutoField(primary_key=True)

    produit_detail = models.ForeignKey(
        ProduitDetailProduit,
        on_delete=models.PROTECT,
        related_name="contrats",
        db_column="IdProduitDetailProduit"
    )

    num_contrat = models.CharField(
        max_length=30,
        unique=True
    )

    date_contrat = models.DateField(default=timezone.localdate)

    type_vente = models.CharField(
        max_length=20,
        choices=TypeVente.choices
    )

    mode_paiement = models.CharField(
        max_length=30,
        choices=ModePaiement.choices
    )

    quantite = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    prix_unitaire = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))]
    )

    pourcentage_securite = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[
            MinValueValidator(Decimal("0.00")),
            MaxValueValidator(Decimal("5.00"))
        ]
    )

    frais_timbre = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))]
    )

    montant_total = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))]
    )

    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.EN_COURS
    )

    observation = models.TextField(
        null=True,
        blank=True
    )

    client = models.ForeignKey(
        Client,
        on_delete=models.PROTECT,
        related_name="contrats",
        db_column="idClient"
    )

    cdex = models.ForeignKey(
        Utilisateur,
        on_delete=models.PROTECT,
        related_name="contrats_cdex",
        db_column="id_cdex"
    )

    directeur = models.ForeignKey(
        Utilisateur,
        on_delete=models.PROTECT,
        related_name="contrats_directeur",
        db_column="id_directeur"
    )

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.PROTECT,
        related_name="contrats_crees",
        db_column="idUtilisateur"
    )

    est_annuler = models.CharField(
        max_length=20,
        choices=Etat.choices
    )

    @property
    def cumul_versement(self):
        return (
            self.versements.filter(
                statut=Versement.Statut.VALIDE
            ).aggregate(
                total=models.Sum("montant_verse")
            )["total"]
            or Decimal("0.00")
        )

    @property
    def reste_a_payer(self):
        return max(
            Decimal("0.00"),
            self.montant_total - self.cumul_versement
        )

    @property
    def cumul_livraison(self):
        return (
            self.livraisons.aggregate(
                total=models.Sum("quantite_livree")
            )["total"]
            or 0
        )

    @property
    def reste_a_livrer(self):
        return max(
            0,
            self.quantite - self.cumul_livraison
        )

    @property
    def honore(self):
        return (
            self.reste_a_payer == Decimal("0.00")
            and self.reste_a_livrer == 0
        )

    def clean(self):
        super().clean()

        if self.produit_detail_id and self.type_vente:
            detail = self.produit_detail.detail_produit

            if self.type_vente == self.TypeVente.LOCAL:
                tarif = detail.prix_unitaire_local
            elif self.type_vente == self.TypeVente.EXTERNE:
                tarif = detail.prix_unitaire_externe
            else:
                return

            if self.prix_unitaire != tarif:
                raise ValidationError({
                    "prix_unitaire": (
                        "Le prix unitaire ne correspond pas "
                        "au tarif du produit sélectionné."
                    )
                })

    def __str__(self):
        return self.num_contrat

    class Meta:
        db_table = "CONTRAT"
        verbose_name = "Contrat"
        verbose_name_plural = "Contrats"
        ordering = ["-date_contrat"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantite__gt=0),
                name="contrat_quantite_positive"
            ),
            models.CheckConstraint(
                condition=Q(prix_unitaire__gte=0),
                name="contrat_prix_positif"
            ),
            models.CheckConstraint(
                condition=Q(montant_total__gte=0),
                name="contrat_montant_positif"
            ),
        ]


# ==========================================================
# 10. VERSEMENT
# ==========================================================

class Versement(models.Model):

    class ModePaiement(models.TextChoices):
        ESPECES = "ESPECES", "Espèces"
        CHEQUE = "CHEQUE", "Chèque"
        VIREMENT = "VIREMENT", "Virement"
        MOBILE_MONEY = "MOBILE_MONEY", "Mobile Money"
        WAVE = "WAVE", "Wave"

    class Statut(models.TextChoices):
        VALIDE = "VALIDE", "Validé"
        ANNULE = "ANNULE", "Annulé"

    idVersement = models.AutoField(primary_key=True)

    num_versement = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )

    date_heure_versement = models.DateTimeField(default=timezone.now)

    montant_verse = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))]
    )

    mode_paiement = models.CharField(
        max_length=30,
        choices=ModePaiement.choices
    )

    nom_banque = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    num_cheque = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    num_odre_virement = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    numero_piece = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    reference = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    lieu = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.VALIDE
    )

    observation = models.TextField(
        null=True,
        blank=True
    )

    contrat = models.ForeignKey(
        Contrat,
        on_delete=models.PROTECT,
        to_field="num_contrat",
        related_name="versements",
        db_column="num_contrat"
    )

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.PROTECT,
        related_name="versements_enregistres",
        db_column="idUtilisateur"
    )

    def clean(self):
        super().clean()

        if self.montant_verse is None or self.montant_verse <= 0:
            raise ValidationError({
                "montant_verse": (
                    "Le montant du versement doit être supérieur à zéro."
                )
            })

        if self.statut == self.Statut.VALIDE and self.contrat_id:
            deja_verse = (
                self.contrat.versements.filter(
                    statut=self.Statut.VALIDE
                ).exclude(
                    pk=self.pk
                ).aggregate(
                    total=models.Sum("montant_verse")
                )["total"]
                or Decimal("0.00")
            )

            if deja_verse + self.montant_verse > self.contrat.montant_total:
                raise ValidationError({
                    "montant_verse": (
                        "Ce versement dépasse le reste à payer du contrat."
                    )
                })

        if self.mode_paiement == self.ModePaiement.CHEQUE:
            if not self.num_cheque or not self.nom_banque:
                raise ValidationError(
                    "Le numéro du chèque et le nom de la banque sont obligatoires."
                )

        if self.mode_paiement == self.ModePaiement.VIREMENT:
            if not self.num_odre_virement or not self.nom_banque:
                raise ValidationError(
                    "Le numéro d'ordre de virement et la banque sont obligatoires."
                )

    def save(self, *args, **kwargs):
        with transaction.atomic():
            super().save(*args, **kwargs)

            if not self.num_versement:
                self.num_versement = f"VERS-{self.pk:06d}"

                type(self).objects.filter(pk=self.pk).update(
                    num_versement=self.num_versement
                )

    def __str__(self):
        return self.num_versement or f"Versement {self.pk}"

    class Meta:
        db_table = "VERSEMENT"
        verbose_name = "Versement"
        verbose_name_plural = "Versements"
        ordering = ["-date_heure_versement"]
        constraints = [
            models.CheckConstraint(
                condition=Q(montant_verse__gt=0),
                name="versement_montant_positif"
            ),
        ]


# ==========================================================
# 11. LIVRAISON
# ==========================================================

class Livraison(models.Model):

    idLivraison = models.AutoField(primary_key=True)

    num_livraison = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )

    date_heure_livraison = models.DateTimeField(default=timezone.now)

    quantite_livree = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    observation = models.TextField(
        null=True,
        blank=True
    )

    contrat = models.ForeignKey(
        Contrat,
        on_delete=models.PROTECT,
        to_field="num_contrat",
        related_name="livraisons",
        db_column="num_contrat"
    )

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.PROTECT,
        related_name="livraisons_enregistrees",
        db_column="idUtilisateur"
    )

    def clean(self):
        super().clean()

        if self.contrat_id and self.quantite_livree:
            deja_livre = (
                self.contrat.livraisons.exclude(
                    pk=self.pk
                ).aggregate(
                    total=models.Sum("quantite_livree")
                )["total"]
                or 0
            )

            if deja_livre + self.quantite_livree > self.contrat.quantite:
                raise ValidationError({
                    "quantite_livree": (
                        "La quantité livrée dépasse "
                        "la quantité prévue au contrat."
                    )
                })

    def save(self, *args, **kwargs):
        with transaction.atomic():
            super().save(*args, **kwargs)

            if not self.num_livraison:
                self.num_livraison = f"LIV-{self.pk:06d}"

                type(self).objects.filter(pk=self.pk).update(
                    num_livraison=self.num_livraison
                )

    def __str__(self):
        return self.num_livraison or f"Livraison {self.pk}"

    class Meta:
        db_table = "LIVRAISON"
        verbose_name = "Livraison"
        verbose_name_plural = "Livraisons"
        ordering = ["-date_heure_livraison"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantite_livree__gt=0),
                name="livraison_quantite_positive"
            ),
        ]


# ==========================================================
# 12. STOCK
# ==========================================================

class Stock(models.Model):

    class TypeMouvement(models.TextChoices):
        ENTREE = "ENTREE", "Entrée"
        SORTIE = "SORTIE", "Sortie"

    idStock = models.AutoField(primary_key=True)

    num_stock = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )

    date_mouvement = models.DateTimeField(default=timezone.now)

    type_mouvement = models.CharField(
        max_length=20,
        choices=TypeMouvement.choices
    )

    quantite = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    provenance = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    stock_initial = models.PositiveIntegerField()

    stock_final = models.PositiveIntegerField()

    motif = models.CharField(max_length=150)

    observation = models.TextField(
        null=True,
        blank=True
    )

    produit = models.ForeignKey(
        Produit,
        on_delete=models.PROTECT,
        related_name="mouvements_stock",
        db_column="idProduit"
    )

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.PROTECT,
        related_name="mouvements_stock_effectues",
        db_column="idUtilisateur"
    )

    def clean(self):
        super().clean()

        if self.type_mouvement == self.TypeMouvement.ENTREE:
            resultat = self.stock_initial + self.quantite

        elif self.type_mouvement == self.TypeMouvement.SORTIE:
            resultat = self.stock_initial - self.quantite

            if resultat < 0:
                raise ValidationError({
                    "quantite": "Le stock disponible est insuffisant."
                })

        else:
            return

        if self.stock_final != resultat:
            raise ValidationError({
                "stock_final": f"Le stock final attendu est {resultat}."
            })

    def save(self, *args, **kwargs):
        with transaction.atomic():
            super().save(*args, **kwargs)

            if not self.num_stock:
                self.num_stock = f"MVT-{self.pk:06d}"

                type(self).objects.filter(pk=self.pk).update(
                    num_stock=self.num_stock
                )

    def __str__(self):
        return self.num_stock or f"Mouvement {self.pk}"

    class Meta:
        db_table = "STOCK"
        verbose_name = "Mouvement de stock"
        verbose_name_plural = "Mouvements de stock"
        ordering = ["-date_mouvement"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantite__gt=0),
                name="stock_quantite_positive"
            ),
            models.CheckConstraint(
                condition=Q(stock_initial__gte=0),
                name="stock_initial_positif"
            ),
            models.CheckConstraint(
                condition=Q(stock_final__gte=0),
                name="stock_final_positif"
            ),
        ]
