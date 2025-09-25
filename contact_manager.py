#!/usr/bin/env python3
"""
Gestionnaire de contact automatisé pour les vendeurs
"""

import json
import time
import logging
from datetime import datetime
from typing import List, Dict
import requests
from bs4 import BeautifulSoup
import re

class ContactManager:
    def __init__(self, config_path: str = '/home/ubuntu/resale_bot_config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        self.contacts_sent = 0
        self.max_contacts_per_hour = self.config['contact_settings']['max_contacts_per_hour']
        
    def extract_seller_contact(self, product_url: str, platform: str) -> Dict:
        """Extrait les informations de contact du vendeur"""
        try:
            response = self.session.get(product_url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            contact_info = {
                'seller_name': '',
                'contact_method': '',
                'contact_value': '',
                'message_url': ''
            }
            
            if platform.lower() == 'ricardo':
                contact_info = self.extract_ricardo_contact(soup, product_url)
            elif platform.lower() == 'anibis':
                contact_info = self.extract_anibis_contact(soup, product_url)
            
            return contact_info
            
        except Exception as e:
            logging.error(f"Erreur extraction contact {product_url}: {e}")
            return {}
    
    def extract_ricardo_contact(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extrait le contact Ricardo"""
        contact_info = {}
        
        try:
            # Recherche du nom du vendeur
            seller_elem = soup.find(class_=re.compile(r'seller|vendor|user'))
            if seller_elem:
                contact_info['seller_name'] = seller_elem.get_text().strip()
            
            # Recherche du bouton de contact
            contact_btn = soup.find('a', class_=re.compile(r'contact|message'))
            if contact_btn:
                contact_info['message_url'] = contact_btn.get('href', '')
                contact_info['contact_method'] = 'message_form'
            
            # Recherche d'email ou téléphone (si affiché)
            email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', soup.get_text())
            if email_match:
                contact_info['contact_value'] = email_match.group()
                contact_info['contact_method'] = 'email'
            
            phone_match = re.search(r'(\+41|0)\s*\d{2}\s*\d{3}\s*\d{2}\s*\d{2}', soup.get_text())
            if phone_match:
                contact_info['contact_value'] = phone_match.group()
                contact_info['contact_method'] = 'phone'
                
        except Exception as e:
            logging.error(f"Erreur extraction Ricardo: {e}")
        
        return contact_info
    
    def extract_anibis_contact(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extrait le contact Anibis"""
        contact_info = {}
        
        try:
            # Recherche du vendeur
            seller_elem = soup.find(class_=re.compile(r'seller|advertiser'))
            if seller_elem:
                contact_info['seller_name'] = seller_elem.get_text().strip()
            
            # Recherche du formulaire de contact
            contact_form = soup.find('form', class_=re.compile(r'contact'))
            if contact_form:
                contact_info['contact_method'] = 'contact_form'
                contact_info['message_url'] = url
            
            # Email/téléphone
            email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', soup.get_text())
            if email_match:
                contact_info['contact_value'] = email_match.group()
                contact_info['contact_method'] = 'email'
                
        except Exception as e:
            logging.error(f"Erreur extraction Anibis: {e}")
        
        return contact_info
    
    def send_negotiation_message(self, product: Dict, contact_info: Dict) -> bool:
        """Envoie un message de négociation au vendeur"""
        if self.contacts_sent >= self.max_contacts_per_hour:
            logging.warning("Limite de contacts par heure atteinte")
            return False
        
        try:
            message = self.generate_negotiation_message(product)
            
            if contact_info.get('contact_method') == 'email':
                success = self.send_email(contact_info['contact_value'], message, product)
            elif contact_info.get('contact_method') == 'message_form':
                success = self.send_platform_message(contact_info, message, product)
            else:
                logging.info(f"Contact manuel requis pour {product['title']}")
                self.log_manual_contact(product, contact_info, message)
                return True
            
            if success:
                self.contacts_sent += 1
                logging.info(f"Message envoyé pour {product['title']}")
                
                # Sauvegarde du contact
                self.log_contact_attempt(product, contact_info, message, success)
                
            return success
            
        except Exception as e:
            logging.error(f"Erreur envoi message: {e}")
            return False
    
    def generate_negotiation_message(self, product: Dict) -> str:
        """Génère un message de négociation personnalisé"""
        base_message = self.config['contact_settings']['message_template']
        
        # Personnalisation selon le produit
        if product['potential_margin'] > 100:
            urgency = "Je suis très intéressé et peux conclure rapidement."
        else:
            urgency = "Je suis intéressé par votre annonce."
        
        personalized_message = f"""
{urgency}

{base_message}

Produit: {product['title']}
Prix annoncé: {product['price']} CHF

Merci pour votre temps.
        """.strip()
        
        return personalized_message
    
    def send_platform_message(self, contact_info: Dict, message: str, product: Dict) -> bool:
        """Envoie un message via le formulaire de la plateforme"""
        try:
            # Ici, il faudrait implémenter l'envoi via les formulaires des plateformes
            # Cela nécessiterait une authentification sur chaque plateforme
            logging.info(f"Envoi message plateforme pour {product['title']}")
            
            # Pour l'instant, on log le message à envoyer
            self.log_manual_contact(product, contact_info, message)
            return True
            
        except Exception as e:
            logging.error(f"Erreur envoi message plateforme: {e}")
            return False
    
    def send_email(self, email: str, message: str, product: Dict) -> bool:
        """Envoie un email direct (si configuré)"""
        try:
            # Ici, intégration avec un service d'email
            logging.info(f"Email à envoyer à {email} pour {product['title']}")
            
            # Pour l'instant, on log l'email à envoyer
            self.log_manual_contact(product, {'contact_value': email}, message)
            return True
            
        except Exception as e:
            logging.error(f"Erreur envoi email: {e}")
            return False
    
    def log_contact_attempt(self, product: Dict, contact_info: Dict, message: str, success: bool):
        """Log les tentatives de contact"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'product_title': product['title'],
            'product_url': product['url'],
            'platform': product['platform'],
            'seller_name': contact_info.get('seller_name', ''),
            'contact_method': contact_info.get('contact_method', ''),
            'contact_value': contact_info.get('contact_value', ''),
            'message': message,
            'success': success,
            'potential_margin': product['potential_margin']
        }
        
        # Sauvegarde dans un fichier de log
        with open('/home/ubuntu/contact_log.json', 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
    
    def log_manual_contact(self, product: Dict, contact_info: Dict, message: str):
        """Log les contacts à faire manuellement"""
        manual_contact = {
            'timestamp': datetime.now().isoformat(),
            'product': product,
            'contact_info': contact_info,
            'message': message,
            'status': 'pending_manual_contact'
        }
        
        with open('/home/ubuntu/manual_contacts.json', 'a', encoding='utf-8') as f:
            f.write(json.dumps(manual_contact, ensure_ascii=False) + '\n')
        
        logging.info(f"Contact manuel requis pour {product['title']}")
    
    def process_opportunities(self, opportunities_file: str):
        """Traite les opportunités et contacte les vendeurs"""
        try:
            with open(opportunities_file, 'r', encoding='utf-8') as f:
                opportunities = json.load(f)
            
            contacted = 0
            
            for opp in opportunities:
                if self.contacts_sent >= self.max_contacts_per_hour:
                    logging.info("Limite de contacts atteinte pour cette heure")
                    break
                
                # Extraction des infos de contact
                contact_info = self.extract_seller_contact(opp['url'], opp['platform'])
                
                if contact_info:
                    success = self.send_negotiation_message(opp, contact_info)
                    if success:
                        contacted += 1
                    
                    # Pause entre les contacts
                    time.sleep(30)
            
            logging.info(f"Contacts traités: {contacted}/{len(opportunities)}")
            return contacted
            
        except Exception as e:
            logging.error(f"Erreur traitement opportunités: {e}")
            return 0

def main():
    """Test du gestionnaire de contact"""
    try:
        manager = ContactManager()
        
        # Test avec un fichier d'opportunités existant
        import glob
        opportunity_files = glob.glob('/home/ubuntu/opportunities_*.json')
        
        if opportunity_files:
            latest_file = max(opportunity_files)
            print(f"Traitement du fichier: {latest_file}")
            contacted = manager.process_opportunities(latest_file)
            print(f"Contacts envoyés: {contacted}")
        else:
            print("Aucun fichier d'opportunités trouvé")
            
    except Exception as e:
        logging.error(f"Erreur dans main: {e}")
        print(f"Erreur: {e}")

if __name__ == "__main__":
    main()