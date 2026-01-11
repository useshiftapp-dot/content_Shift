"""
Agent 3: The Connector
Publishes drafts to Typefully and updates the Excel status.
"""

from typing import List, Dict, Optional
import requests

import config


class TypefullyAPIError(Exception):
    """Custom exception for Typefully API errors."""
    pass


class Connector:
    """
    The Connector agent handles communication with the Typefully API.
    It creates drafts and manages the publication workflow.
    """
    
    def __init__(self, api_key: Optional[str] = None, social_set_id: Optional[str] = None):
        self.api_key = api_key or config.TYPEFULLY_API_KEY
        self.social_set_id = social_set_id or config.TYPEFULLY_SOCIAL_SET_ID
        self.base_url = config.TYPEFULLY_API_BASE_URL
        
        self._session = requests.Session()
        self._session.headers.update({
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        })
    
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict:
        """
        Make an authenticated request to the Typefully API.
        
        Args:
            method: HTTP method (GET, POST, PATCH, DELETE).
            endpoint: API endpoint (without base URL).
            data: Optional JSON data for the request body.
            
        Returns:
            JSON response from the API.
            
        Raises:
            TypefullyAPIError: If the request fails.
        """
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = self._session.request(method, url, json=data)
            
            # Handle rate limiting
            if response.status_code == 429:
                raise TypefullyAPIError("Rate limit exceeded. Try again later.")
            
            # Handle other errors
            if response.status_code >= 400:
                error_data = response.json() if response.text else {}
                error_msg = error_data.get('error', {}).get('message', response.text)
                raise TypefullyAPIError(f"API error ({response.status_code}): {error_msg}")
            
            # Return empty dict for 204 No Content
            if response.status_code == 204:
                return {}
            
            return response.json()
            
        except requests.RequestException as e:
            raise TypefullyAPIError(f"Request failed: {str(e)}")
    
    def get_me(self) -> Dict:
        """Get the current authenticated user."""
        return self._make_request('GET', '/me')
    
    def list_social_sets(self) -> List[Dict]:
        """List all available social sets (accounts)."""
        response = self._make_request('GET', '/social-sets')
        return response.get('results', [])
    
    def create_draft(self, tweets: List[str], tags: Optional[List[str]] = None,
                     share: bool = False) -> Dict:
        """
        Create a new draft on Typefully.
        
        Args:
            tweets: List of tweet texts (single item for post, multiple for thread).
            tags: Optional list of tags to apply (e.g., ['daily-log']).
            share: Whether to enable sharing for this draft.
            
        Returns:
            The created draft response from the API.
        """
        # Build the posts array for X platform
        posts = [{'text': tweet} for tweet in tweets]
        
        payload = {
            'platforms': {
                'x': {
                    'enabled': True,
                    'posts': posts
                }
            }
        }
        
        if tags:
            payload['tags'] = tags
        
        if share:
            payload['share'] = True
        
        endpoint = f'/social-sets/{self.social_set_id}/drafts'
        return self._make_request('POST', endpoint, payload)
    
    def list_drafts(self, status: Optional[str] = None, limit: int = 10) -> List[Dict]:
        """
        List drafts for the social set.
        
        Args:
            status: Optional filter by status (draft, published, scheduled, error).
            limit: Maximum number of drafts to return.
            
        Returns:
            List of draft objects.
        """
        endpoint = f'/social-sets/{self.social_set_id}/drafts?limit={limit}'
        if status:
            endpoint += f'&status={status}'
        
        response = self._make_request('GET', endpoint)
        return response.get('results', [])
    
    def get_draft(self, draft_id: int) -> Dict:
        """Get a specific draft by ID."""
        endpoint = f'/social-sets/{self.social_set_id}/drafts/{draft_id}'
        return self._make_request('GET', endpoint)
    
    def delete_draft(self, draft_id: int) -> None:
        """Delete a draft."""
        endpoint = f'/social-sets/{self.social_set_id}/drafts/{draft_id}'
        self._make_request('DELETE', endpoint)
    
    def test_connection(self) -> bool:
        """
        Test the API connection and credentials.
        
        Returns:
            True if connection is successful, False otherwise.
        """
        try:
            user = self.get_me()
            print(f"[Connector] Connected as: {user.get('email', 'Unknown')}")
            return True
        except TypefullyAPIError as e:
            print(f"[Connector] Connection failed: {e}")
            return False


if __name__ == "__main__":
    # Test the connector
    connector = Connector()
    
    if connector.test_connection():
        print("\n[Connector] Listing social sets...")
        social_sets = connector.list_social_sets()
        for ss in social_sets:
            print(f"  - ID: {ss.get('id')}, Name: {ss.get('name', 'N/A')}")
