import requests

url = "https://correios-rastreamento-de-encomendas.p.rapidapi.com/track"

codRastreio = "BR266271642754X"

querystring = {"tracking_code": codRastreio, "confidence_level": "high"}

headers = {
	"x-rapidapi-key": "3618b5d1d7msh360d01812e4e69bp1b416djsnc48bdb439ea0",
	"x-rapidapi-host": "correios-rastreamento-de-encomendas.p.rapidapi.com",
	"Content-Type": "application/json"
}

response = requests.get(url, headers=headers, params=querystring)

print(response.json())