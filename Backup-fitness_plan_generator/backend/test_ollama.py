import requests

def test_ollama_generate():
    url = "http://localhost:11434/api/generate"  # Default Ollama API endpoint
    payload = {
        "model": "mistral:latest",  # Make sure this matches the model you have installed
        "prompt": "Generate a simple beginner cardio workout plan for 30 minutes",  # Example prompt
        "stream": False  # Disable streaming to get a complete response
    }

    # Send the request to Ollama
    response = requests.post(url, json=payload)
    
    # Check if the request was successful
    if response.status_code == 200:
        print("Generation Success!")
        print("Generated Plan:", response.json())  # Print the response from Ollama
    else:
        print(f"Error: {response.status_code}")
        print(response.text)

# Run the function to test Ollama
test_ollama_generate()
