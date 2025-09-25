#!/usr/bin/env python3
"""
Bot d'analyse des opportunités de revente sur les plateformes suisses
Analyse Ricardo, Anibis, Tutti pour identifier les bonnes affaires
"""

import requests
import json
import time
import re
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from dataclasses import dataclass
from typing import List, Dict, Optional
import logging
from urllib.parse import urljoin, quote
import statistics

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/home/ubuntu/resale_bot.log'),
        logging.StreamHandler()
    ]
)

@dataclass
class Product:
    title: str
    price: float
    url: str
    platform: str
    seller_contact: str
    estimated_market_price: float
    potential_margin: float
    turnover_score: float
    category: str
    condition: str
    posted_date: datetime

class ResaleAnalyzer:
    def __init__(self, config_path: str = '/home/ubuntu/resale_bot_config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        # Catégories à analyser (produits avec fort potentiel de revente)
        self.target_categories = [
            'electronique', 'informatique', 'telephonie', 'photo', 'gaming',
            'montres', 'bijoux', 'sport', 'mode', 'maison', 'jardin'
        ]
        
    def get_market_price_estimate(self, product_name: str, category: str) -> float:
        """Estime le prix de marché d'un produit"""
        try:
            # Recherche sur plusieurs plateformes pour obtenir une moyenne
            prices = []
            
            # Recherche sur Ricardo
            ricardo_prices = self.search_ricardo_prices(product_name)
            prices.extend(ricardo_prices)
            
            # Recherche sur Anibis
            anibis_prices = self.search_anibis_prices(product_name)
            prices.extend(anibis_prices)
            
            # Recherche prix neuf (approximation via recherche web)
            retail_price = self.estimate_retail_price(product_name)
            if retail_price:
                # Prix d'occasion estimé à 60-80% du neuf selon la catégorie
                if category in ['electronique', 'informatique']:
                    prices.append(retail_price * 0.65)
                else:
                    prices.append(retail_price * 0.75)
            
            if prices:
                return statistics.median(prices)
            return 0
            
        except Exception as e:
            logging.error(f"Erreur estimation prix pour {product_name}: {e}")
            return 0
    
    def search_ricardo_prices(self, product_name: str) -> List[float]:
        """Recherche les prix sur Ricardo"""
        try:
            search_url = f"https://www.ricardo.ch/fr/s/{quote(product_name)}"
            response = self.session.get(search_url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            prices = []
            price_elements = soup.find_all(class_=re.compile(r'price|amount'))
            
            for element in price_elements:
                price_text = element.get_text().strip()
                price_match = re.search(r'(\d+(?:\.\d+)?)', price_text.replace(',', '.'))
                if price_match:
                    price = float(price_match.group(1))
                    if 10 <= price <= 10000:  # Filtre les prix aberrants
                        prices.append(price)
            
            return prices[:10]  # Limite à 10 résultats
            
        except Exception as e:
            logging.error(f"Erreur recherche Ricardo: {e}")
            return []
    
    def search_anibis_prices(self, product_name: str) -> List[float]:
        """Recherche les prix sur Anibis"""
        try:
            search_url = f"https://www.anibis.ch/fr/c/--{quote(product_name)}"
            response = self.session.get(search_url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            prices = []
            price_elements = soup.find_all(class_=re.compile(r'price|cost'))
            
            for element in price_elements:
                price_text = element.get_text().strip()
                price_match = re.search(r'(\d+(?:\.\d+)?)', price_text.replace(',', '.'))
                if price_match:
                    price = float(price_match.group(1))
                    if 10 <= price <= 10000:
                        prices.append(price)
            
            return prices[:10]
            
        except Exception as e:
            logging.error(f"Erreur recherche Anibis: {e}")
            return []
    
    def estimate_retail_price(self, product_name: str) -> Optional[float]:
        """Estime le prix neuf via recherche web"""
        try:
            # Recherche sur des sites de prix suisses
            search_terms = f"{product_name} prix suisse neuf"
            # Ici on pourrait intégrer une API de recherche de prix
            # Pour l'instant, retourne None
            return None
            
        except Exception as e:
            logging.error(f"Erreur estimation prix neuf: {e}")
            return None
    
    def calculate_turnover_score(self, product_name: str, category: str) -> float:
        """Calcule un score de rotation des stocks basé sur la fréquence des annonces"""
        try:
            # Compte le nombre d'annonces similaires sur les 30 derniers jours
            recent_listings = 0
            total_listings = 0
            
            # Recherche sur Ricardo
            ricardo_count = self.count_recent_listings_ricardo(product_name)
            recent_listings += ricardo_count
            
            # Recherche sur Anibis
            anibis_count = self.count_recent_listings_anibis(product_name)
            recent_listings += anibis_count
            
            # Score basé sur la fréquence (plus il y a d'annonces, plus c'est liquide)
            if recent_listings > 20:
                return 0.9
            elif recent_listings > 10:
                return 0.7
            elif recent_listings > 5:
                return 0.5
            else:
                return 0.3
                
        except Exception as e:
            logging.error(f"Erreur calcul turnover: {e}")
            return 0.3
    
    def count_recent_listings_ricardo(self, product_name: str) -> int:
        """Compte les annonces récentes sur Ricardo"""
        try:
            search_url = f"https://www.ricardo.ch/fr/s/{quote(product_name)}"
            response = self.session.get(search_url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Compte les éléments d'annonces
            listings = soup.find_all(class_=re.compile(r'listing|item|product'))
            return len(listings)
            
        except Exception as e:
            logging.error(f"Erreur comptage Ricardo: {e}")
            return 0
    
    def count_recent_listings_anibis(self, product_name: str) -> int:
        """Compte les annonces récentes sur Anibis"""
        try:
            search_url = f"https://www.anibis.ch/fr/c/--{quote(product_name)}"
            response = self.session.get(search_url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            listings = soup.find_all(class_=re.compile(r'listing|ad|item'))
            return len(listings)
            
        except Exception as e:
            logging.error(f"Erreur comptage Anibis: {e}")
            return 0
    
    def scrape_ricardo_opportunities(self) -> List[Product]:
        """Scrape les opportunités sur Ricardo"""
        opportunities = []
        
        try:
            for category in self.target_categories:
                logging.info(f"Analyse Ricardo - catégorie: {category}")
                
                # URL de recherche par catégorie
                search_url = f"https://www.ricardo.ch/fr/s/{category}"
                response = self.session.get(search_url)
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Extraction des annonces
                listings = soup.find_all(class_=re.compile(r'listing|item'))
                
                for listing in listings[:20]:  # Limite à 20 par catégorie
                    try:
                        title_elem = listing.find(class_=re.compile(r'title|name'))
                        price_elem = listing.find(class_=re.compile(r'price|amount'))
                        link_elem = listing.find('a')
                        
                        if not all([title_elem, price_elem, link_elem]):
                            continue
                        
                        title = title_elem.get_text().strip()
                        price_text = price_elem.get_text().strip()
                        price_match = re.search(r'(\d+(?:\.\d+)?)', price_text.replace(',', '.'))
                        
                        if not price_match:
                            continue
                        
                        price = float(price_match.group(1))
                        url = urljoin("https://www.ricardo.ch", link_elem.get('href', ''))
                        
                        # Analyse du potentiel
                        market_price = self.get_market_price_estimate(title, category)
                        turnover_score = self.calculate_turnover_score(title, category)
                        
                        if market_price > 0:
                            potential_margin = market_price - price
                            
                            # Filtre selon les critères
                            if (potential_margin >= self.config['analysis_criteria']['minimum_margin'] and
                                turnover_score >= self.config['analysis_criteria']['high_turnover_threshold']):
                                
                                product = Product(
                                    title=title,
                                    price=price,
                                    url=url,
                                    platform='Ricardo',
                                    seller_contact='',  # À extraire de la page détail
                                    estimated_market_price=market_price,
                                    potential_margin=potential_margin,
                                    turnover_score=turnover_score,
                                    category=category,
                                    condition='occasion',
                                    posted_date=datetime.now()
                                )
                                
                                opportunities.append(product)
                                logging.info(f"Opportunité trouvée: {title} - Marge: {potential_margin:.2f} CHF")
                    
                    except Exception as e:
                        logging.error(f"Erreur traitement annonce Ricardo: {e}")
                        continue
                
                time.sleep(2)  # Pause entre les catégories
                
        except Exception as e:
            logging.error(f"Erreur scraping Ricardo: {e}")
        
        return opportunities
    
    def scrape_anibis_opportunities(self) -> List[Product]:
        """Scrape les opportunités sur Anibis"""
        opportunities = []
        
        try:
            for category in self.target_categories:
                logging.info(f"Analyse Anibis - catégorie: {category}")
                
                search_url = f"https://www.anibis.ch/fr/c/{category}"
                response = self.session.get(search_url)
                soup = BeautifulSoup(response.content, 'html.parser')
                
                listings = soup.find_all(class_=re.compile(r'ad|listing|item'))
                
                for listing in listings[:20]:
                    try:
                        title_elem = listing.find(class_=re.compile(r'title|name'))
                        price_elem = listing.find(class_=re.compile(r'price|cost'))
                        link_elem = listing.find('a')
                        
                        if not all([title_elem, price_elem, link_elem]):
                            continue
                        
                        title = title_elem.get_text().strip()
                        price_text = price_elem.get_text().strip()
                        price_match = re.search(r'(\d+(?:\.\d+)?)', price_text.replace(',', '.'))
                        
                        if not price_match:
                            continue
                        
                        price = float(price_match.group(1))
                        url = urljoin("https://www.anibis.ch", link_elem.get('href', ''))
                        
                        market_price = self.get_market_price_estimate(title, category)
                        turnover_score = self.calculate_turnover_score(title, category)
                        
                        if market_price > 0:
                            potential_margin = market_price - price
                            
                            if (potential_margin >= self.config['analysis_criteria']['minimum_margin'] and
                                turnover_score >= self.config['analysis_criteria']['high_turnover_threshold']):
                                
                                product = Product(
                                    title=title,
                                    price=price,
                                    url=url,
                                    platform='Anibis',
                                    seller_contact='',
                                    estimated_market_price=market_price,
                                    potential_margin=potential_margin,
                                    turnover_score=turnover_score,
                                    category=category,
                                    condition='occasion',
                                    posted_date=datetime.now()
                                )
                                
                                opportunities.append(product)
                                logging.info(f"Opportunité trouvée: {title} - Marge: {potential_margin:.2f} CHF")
                    
                    except Exception as e:
                        logging.error(f"Erreur traitement annonce Anibis: {e}")
                        continue
                
                time.sleep(2)
                
        except Exception as e:
            logging.error(f"Erreur scraping Anibis: {e}")
        
        return opportunities
    
    def analyze_opportunities(self) -> List[Product]:
        """Analyse complète des opportunités sur toutes les plateformes"""
        logging.info("Début de l'analyse des opportunités")
        
        all_opportunities = []
        
        # Scraping Ricardo
        if self.config['platforms']['ricardo']['enabled']:
            ricardo_ops = self.scrape_ricardo_opportunities()
            all_opportunities.extend(ricardo_ops)
        
        # Scraping Anibis
        if self.config['platforms']['anibis']['enabled']:
            anibis_ops = self.scrape_anibis_opportunities()
            all_opportunities.extend(anibis_ops)
        
        # Tri par marge potentielle décroissante
        all_opportunities.sort(key=lambda x: x.potential_margin, reverse=True)
        
        logging.info(f"Analyse terminée. {len(all_opportunities)} opportunités trouvées")
        return all_opportunities
    
    def save_opportunities(self, opportunities: List[Product]):
        """Sauvegarde les opportunités dans un fichier"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"/home/ubuntu/opportunities_{timestamp}.json"
        
        data = []
        for opp in opportunities:
            data.append({
                'title': opp.title,
                'price': opp.price,
                'url': opp.url,
                'platform': opp.platform,
                'estimated_market_price': opp.estimated_market_price,
                'potential_margin': opp.potential_margin,
                'turnover_score': opp.turnover_score,
                'category': opp.category,
                'timestamp': datetime.now().isoformat()
            })
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logging.info(f"Opportunités sauvegardées dans {filename}")
        return filename

def main():
    """Fonction principale"""
    try:
        analyzer = ResaleAnalyzer()
        opportunities = analyzer.analyze_opportunities()
        
        if opportunities:
            filename = analyzer.save_opportunities(opportunities)
            
            # Affichage des meilleures opportunités
            print(f"\n=== TOP 10 OPPORTUNITÉS ===")
            for i, opp in enumerate(opportunities[:10], 1):
                print(f"{i}. {opp.title}")
                print(f"   Prix: {opp.price} CHF")
                print(f"   Prix marché estimé: {opp.estimated_market_price:.2f} CHF")
                print(f"   Marge potentielle: {opp.potential_margin:.2f} CHF")
                print(f"   Score rotation: {opp.turnover_score:.2f}")
                print(f"   Plateforme: {opp.platform}")
                print(f"   URL: {opp.url}")
                print("-" * 50)
        else:
            print("Aucune opportunité trouvée avec les critères actuels")
            
    except Exception as e:
        logging.error(f"Erreur dans main: {e}")
        print(f"Erreur: {e}")

if __name__ == "__main__":
    main()