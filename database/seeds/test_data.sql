-- Stock Plus - Dados Fictícios para Testes
-- Executado automaticamente apenas no modo de teste (postgres-test / .env.test).
-- NÃO deve ser usado em ambiente de produção.

BEGIN;

-- 1. Usuários fictícios de teste (hashes ilustrativos apenas para ambiente de teste)
INSERT INTO users (id, name, username, password_hash, role, active)
VALUES
    ('11111111-1111-1111-1111-111111111101', 'Administrador Teste', 'admin.teste', '$2b$12$TESTONLYDUMMYHASH000000000000000000000000000000000001', 'ADMIN', true),
    ('11111111-1111-1111-1111-111111111102', 'Gerente Teste', 'gerente.teste', '$2b$12$TESTONLYDUMMYHASH000000000000000000000000000000000002', 'MANAGER', true),
    ('11111111-1111-1111-1111-111111111103', 'Operador Caixa Teste', 'caixa.teste', '$2b$12$TESTONLYDUMMYHASH000000000000000000000000000000000003', 'OPERATOR', true)
ON CONFLICT (username) DO NOTHING;

-- 2. Categorias fictícias
INSERT INTO categories (id, name, description, color, icon, display_order)
VALUES
    ('22222222-2222-2222-2222-222222222201', 'Tradicional', 'Sabores clássicos de linha tradicional', '#F97316', 'icecream', 1),
    ('22222222-2222-2222-2222-222222222202', 'Gourmet', 'Linha especial com ingredientes selecionados', '#8B5CF6', 'star', 2),
    ('22222222-2222-2222-2222-222222222203', 'Recheado', 'Picolés com recheio cremoso', '#EC4899', 'cake', 3),
    ('22222222-2222-2222-2222-222222222204', 'Light', 'Opções com redução ou zero açúcar', '#10B981', 'eco', 4)
ON CONFLICT (name) DO NOTHING;

-- 3. Faixas de preço fictícias (1-19, 20-49, 50+)
INSERT INTO price_tiers (id, minimum_quantity, maximum_quantity, display_order)
SELECT '33333333-3333-3333-3333-333333333301', 1, 19, 1
WHERE NOT EXISTS (SELECT 1 FROM price_tiers WHERE id = '33333333-3333-3333-3333-333333333301');

INSERT INTO price_tiers (id, minimum_quantity, maximum_quantity, display_order)
SELECT '33333333-3333-3333-3333-333333333302', 20, 49, 2
WHERE NOT EXISTS (SELECT 1 FROM price_tiers WHERE id = '33333333-3333-3333-3333-333333333302');

INSERT INTO price_tiers (id, minimum_quantity, maximum_quantity, display_order)
SELECT '33333333-3333-3333-3333-333333333303', 50, NULL, 3
WHERE NOT EXISTS (SELECT 1 FROM price_tiers WHERE id = '33333333-3333-3333-3333-333333333303');

-- 4. Tabela de preços por categoria e faixa
INSERT INTO category_prices (category_id, price_tier_id, price)
VALUES
    -- Tradicional
    ('22222222-2222-2222-2222-222222222201', '33333333-3333-3333-3333-333333333301', 3.50),
    ('22222222-2222-2222-2222-222222222201', '33333333-3333-3333-3333-333333333302', 3.00),
    ('22222222-2222-2222-2222-222222222201', '33333333-3333-3333-3333-333333333303', 2.50),
    -- Gourmet
    ('22222222-2222-2222-2222-222222222202', '33333333-3333-3333-3333-333333333301', 5.00),
    ('22222222-2222-2222-2222-222222222202', '33333333-3333-3333-3333-333333333302', 4.50),
    ('22222222-2222-2222-2222-222222222202', '33333333-3333-3333-3333-333333333303', 4.00),
    -- Recheado
    ('22222222-2222-2222-2222-222222222203', '33333333-3333-3333-3333-333333333301', 6.00),
    ('22222222-2222-2222-2222-222222222203', '33333333-3333-3333-3333-333333333302', 5.50),
    ('22222222-2222-2222-2222-222222222203', '33333333-3333-3333-3333-333333333303', 5.00),
    -- Light
    ('22222222-2222-2222-2222-222222222204', '33333333-3333-3333-3333-333333333301', 5.50),
    ('22222222-2222-2222-2222-222222222204', '33333333-3333-3333-3333-333333333302', 5.00),
    ('22222222-2222-2222-2222-222222222204', '33333333-3333-3333-3333-333333333303', 4.50)
ON CONFLICT (category_id, price_tier_id) DO NOTHING;

-- 5. Tags fictícias
INSERT INTO tags (id, name, description)
VALUES
    ('44444444-4444-4444-4444-444444444401', 'Sem Açúcar', 'Produtos sem adição de açúcar'),
    ('44444444-4444-4444-4444-444444444402', 'Sem Lactose', 'Produtos livres de lactose'),
    ('44444444-4444-4444-4444-444444444403', 'Promoção', 'Sabores em destaque promocional')
ON CONFLICT (name) DO NOTHING;

-- 6. Produtos fictícios
INSERT INTO products (id, category_id, name, description, barcode, unit_cost, stock_quantity, display_order)
VALUES
    ('55555555-5555-5555-5555-555555555501', '22222222-2222-2222-2222-222222222201', 'Morango', 'Picolé tradicional de morango', '7890000000011', 1.20, 100, 1),
    ('55555555-5555-5555-5555-555555555502', '22222222-2222-2222-2222-222222222202', 'Chocolate Belga', 'Picolé gourmet de chocolate meio amargo', '7890000000028', 2.10, 60, 2),
    ('55555555-5555-5555-5555-555555555503', '22222222-2222-2222-2222-222222222203', 'Maracujá Trufado', 'Picolé recheado com trufa de chocolate', NULL, 2.50, 40, 3),
    ('55555555-5555-5555-5555-555555555504', '22222222-2222-2222-2222-222222222204', 'Limão Zero', 'Picolé refrescante zero açúcar e zero lactose', '7890000000042', 2.00, 30, 4)
ON CONFLICT (id) DO NOTHING;

-- 7. Associação Produto <-> Tag
INSERT INTO product_tags (product_id, tag_id)
VALUES
    ('55555555-5555-5555-5555-555555555501', '44444444-4444-4444-4444-444444444403'),
    ('55555555-5555-5555-5555-555555555504', '44444444-4444-4444-4444-444444444401'),
    ('55555555-5555-5555-5555-555555555504', '44444444-4444-4444-4444-444444444402')
ON CONFLICT (product_id, tag_id) DO NOTHING;

-- 8. Formas de pagamento fictícias (com taxas para testar cálculos)
INSERT INTO payment_methods (id, name, percentage_fee, fixed_fee, settlement_days, color, icon, display_order)
VALUES
    ('66666666-6666-6666-6666-666666666601', 'Dinheiro', 0.00, 0.00, 0, '#22C55E', 'payments', 1),
    ('66666666-6666-6666-6666-666666666602', 'Pix', 0.00, 0.00, 0, '#06B6D4', 'qr_code', 2),
    ('66666666-6666-6666-6666-666666666603', 'Cartão de Débito', 1.99, 0.00, 1, '#3B82F6', 'credit_card', 3),
    ('66666666-6666-6666-6666-666666666604', 'Cartão de Crédito', 4.99, 0.50, 30, '#8B5CF6', 'credit_card', 4)
ON CONFLICT (name) DO NOTHING;

-- 9. Motivos extras de estoque úteis em testes operacionais
INSERT INTO stock_movement_reasons (id, name, movement_type, affects_stock, display_order)
VALUES
    ('77777777-7777-7777-7777-777777777701', 'Production', 'ENTRY', true, 3),
    ('77777777-7777-7777-7777-777777777702', 'Loss', 'EXIT', true, 4),
    ('77777777-7777-7777-7777-777777777703', 'Tasting', 'EXIT', true, 5),
    ('77777777-7777-7777-7777-777777777704', 'Internal Consumption', 'EXIT', true, 6),
    ('77777777-7777-7777-7777-777777777705', 'Stock Adjustment Entry', 'ENTRY', true, 7),
    ('77777777-7777-7777-7777-777777777706', 'Stock Adjustment Exit', 'EXIT', true, 8)
ON CONFLICT (name) DO NOTHING;

-- 10. Clientes fictícios (lembrando que cliente é opcional na venda)
INSERT INTO customers (id, name, phone, email, notes, document)
VALUES
    ('88888888-8888-8888-8888-888888888801', 'Maria Silva', '11999990001', 'maria.teste@example.com', 'Cliente recorrente de festas', '12345678901'),
    ('88888888-8888-8888-8888-888888888802', 'João Oliveira', '11999990002', NULL, 'Sem CPF cadastrado', NULL)
ON CONFLICT (id) DO NOTHING;

-- 11. Vendas fictícias de exemplo (1 rápida sem cliente + pagamento múltiplo; 1 com cliente)
INSERT INTO sale_orders (
    id, customer_id, user_id, order_status_id,
    total_quantity, subtotal, discount, surcharge, total_amount, total_fee_amount, notes
)
VALUES
    -- Venda 1: Sem cliente (balcão rápido), 25 unidades (faixa 20-49), paga em Pix + Débito
    (
        '99999999-9999-9999-9999-999999999901',
        NULL,
        '11111111-1111-1111-1111-111111111103',
        (SELECT id FROM order_statuses WHERE name = 'Finished'),
        25, 90.00, 0.00, 0.00, 90.00, 1.00,
        'Venda teste rápida sem cliente com pagamento múltiplo (Pix + Débito)'
    ),
    -- Venda 2: Com cliente, 5 unidades (faixa 1-19), desconto de R$ 2,50, paga em Dinheiro
    (
        '99999999-9999-9999-9999-999999999902',
        '88888888-8888-8888-8888-888888888801',
        '11111111-1111-1111-1111-111111111103',
        (SELECT id FROM order_statuses WHERE name = 'Finished'),
        5, 27.50, 2.50, 0.00, 25.00, 0.00,
        'Venda teste com cliente identificado e desconto'
    )
ON CONFLICT (id) DO NOTHING;

-- Itens das vendas fictícias
INSERT INTO order_items (id, order_id, product_id, category_id, price_tier_id, quantity, unit_cost, unit_price, subtotal)
VALUES
    ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaa01', '99999999-9999-9999-9999-999999999901', '55555555-5555-5555-5555-555555555501', '22222222-2222-2222-2222-222222222201', '33333333-3333-3333-3333-333333333302', 15, 1.20, 3.00, 45.00),
    ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaa02', '99999999-9999-9999-9999-999999999901', '55555555-5555-5555-5555-555555555502', '22222222-2222-2222-2222-222222222202', '33333333-3333-3333-3333-333333333302', 10, 2.10, 4.50, 45.00),
    ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaa03', '99999999-9999-9999-9999-999999999902', '55555555-5555-5555-5555-555555555504', '22222222-2222-2222-2222-222222222204', '33333333-3333-3333-3333-333333333301', 5, 2.00, 5.50, 27.50)
ON CONFLICT (id) DO NOTHING;

-- Pagamentos das vendas fictícias (incluindo pagamento múltiplo na Venda 1)
INSERT INTO sale_order_payments (id, order_id, payment_method_id, amount, percentage_fee, fixed_fee, fee_amount, net_amount, settlement_days)
VALUES
    ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbb01', '99999999-9999-9999-9999-999999999901', '66666666-6666-6666-6666-666666666602', 40.00, 0.00, 0.00, 0.00, 40.00, 0),
    ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbb02', '99999999-9999-9999-9999-999999999901', '66666666-6666-6666-6666-666666666603', 50.00, 1.99, 0.00, 1.00, 49.00, 1),
    ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbb03', '99999999-9999-9999-9999-999999999902', '66666666-6666-6666-6666-666666666601', 25.00, 0.00, 0.00, 0.00, 25.00, 0)
ON CONFLICT (id) DO NOTHING;

-- 12. Movimentações de estoque consistentes com os saldos atuais dos produtos
INSERT INTO stock_movements (id, product_id, user_id, stock_movement_reason_id, sale_order_id, quantity, notes)
VALUES
    -- Entradas de produção inicial
    ('cccccccc-cccc-cccc-cccc-cccccccccc01', '55555555-5555-5555-5555-555555555501', '11111111-1111-1111-1111-111111111101', (SELECT id FROM stock_movement_reasons WHERE name = 'Production'), NULL, 115, 'Lote inicial de teste'),
    ('cccccccc-cccc-cccc-cccc-cccccccccc02', '55555555-5555-5555-5555-555555555502', '11111111-1111-1111-1111-111111111101', (SELECT id FROM stock_movement_reasons WHERE name = 'Production'), NULL, 70, 'Lote inicial de teste'),
    ('cccccccc-cccc-cccc-cccc-cccccccccc03', '55555555-5555-5555-5555-555555555503', '11111111-1111-1111-1111-111111111101', (SELECT id FROM stock_movement_reasons WHERE name = 'Production'), NULL, 40, 'Lote inicial de teste'),
    ('cccccccc-cccc-cccc-cccc-cccccccccc04', '55555555-5555-5555-5555-555555555504', '11111111-1111-1111-1111-111111111101', (SELECT id FROM stock_movement_reasons WHERE name = 'Production'), NULL, 35, 'Lote inicial de teste'),
    -- Saídas referentes às vendas fictícias
    ('cccccccc-cccc-cccc-cccc-cccccccccc05', '55555555-5555-5555-5555-555555555501', '11111111-1111-1111-1111-111111111103', (SELECT id FROM stock_movement_reasons WHERE name = 'Sale'), '99999999-9999-9999-9999-999999999901', 15, 'Baixa automática Venda Teste 1'),
    ('cccccccc-cccc-cccc-cccc-cccccccccc06', '55555555-5555-5555-5555-555555555502', '11111111-1111-1111-1111-111111111103', (SELECT id FROM stock_movement_reasons WHERE name = 'Sale'), '99999999-9999-9999-9999-999999999901', 10, 'Baixa automática Venda Teste 1'),
    ('cccccccc-cccc-cccc-cccc-cccccccccc07', '55555555-5555-5555-5555-555555555504', '11111111-1111-1111-1111-111111111103', (SELECT id FROM stock_movement_reasons WHERE name = 'Sale'), '99999999-9999-9999-9999-999999999902', 5, 'Baixa automática Venda Teste 2')
ON CONFLICT (id) DO NOTHING;

-- 13. Configurações globais fictícias
INSERT INTO settings (category, key, value, value_type, description, editable)
VALUES
    ('sales', 'allow_negative_stock', 'false', 'BOOLEAN', 'Permite finalizar vendas com estoque negativo', true),
    ('store', 'store_name', 'Stock Plus Teste', 'STRING', 'Nome de exibição da loja', true)
ON CONFLICT (category, key) DO NOTHING;

COMMIT;
