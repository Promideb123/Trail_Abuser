import pandas as pd
import random

# Sample data template with bandwidth-based tiers
data = {
    'ClientID': [f'CLI-{i:04d}' for i in range(1, 51)],
    'BRAS_ID': [random.choice(['10.0.0.1', '10.0.0.2', '10.0.0.3', '10.0.0.4']) for _ in range(50)],
    'client_ip': [f'192.168.{random.randint(1,255)}.{random.randint(1,254)}' for _ in range(50)],
    'Bandwidth': random.choices([5, 10, 15, 20, 25, 35, 45, 50, 75, 100, 150, 200, 300], k=50),
    'Package': random.choices([550, 600, 750, 850, 1200, 2500], k=50),
    'Usage_GB': [round(random.uniform(100, 6000), 2) for _ in range(50)]
}

df = pd.DataFrame(data)
df.to_excel('sample_template_new.xlsx', index=False)
print('Created sample_template_new.xlsx with 50 clients')
print('\nTier Distribution:')
print('Tier 1 (1-20 Mb): Bandwidth 5, 10, 15, 20')
print('Tier 2 (21-40 Mb): Bandwidth 25, 35, 45')
print('Tier 3 (41-300 Mb): Bandwidth 50, 75, 100, 150, 200, 300')